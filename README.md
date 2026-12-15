# YouTube analytics pipeline: Databricks, dbt and Airflow

[![dbt Weekly Run](https://github.com/mfearing1234/youtube-analytics-dbt-pipeline/actions/workflows/dbt_scheduled_run.yml/badge.svg)](https://github.com/mfearing1234/youtube-analytics-dbt-pipeline/actions/workflows/dbt_scheduled_run.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This is an end-to-end batch pipeline that pulls channel data from the YouTube Data API v3 into Delta tables on Databricks. dbt then models it through a Bronze, Silver and Gold medallion architecture into a reporting table of engagement metrics for Call of Duty Zombies content. A weekly GitHub Actions workflow builds and tests the dbt layer. A Dockerized Apache Airflow 3 deployment runs the same models as a layer-by-layer DAG.

## What this project covers

- REST API ingestion with pagination and request batching, written in PySpark against explicit `StructType` schemas
- Append-only Delta Lake tables in Unity Catalog, with an `ingested_at` audit column on every row
- A dbt project split into Bronze, Silver and Gold layers, each with its own schema, materialization and tag
- Deduplication of append-only raw data using window functions (`QUALIFY ROW_NUMBER()`)
- Data tests (`unique`, `not_null`) and column-level documentation in dbt YAML
- Scheduled CI/CD in GitHub Actions, with warehouse credentials held as repository secrets
- Orchestration in Apache Airflow 3 (TaskFlow `@dag` API, retries, run timeouts, no overlapping runs) on Docker Compose with Postgres

## Architecture

```mermaid
flowchart TD
    A[YouTube Data API v3<br/>channels · playlists · playlistItems · videos] -->|PySpark notebook<br/>on Databricks compute| B[("Delta tables, youtube schema<br/>playlists · videos · playlist_videos")]
    B --> C["dbt Bronze<br/>staging views, deduplicated"]
    C --> D["dbt Silver<br/>int_playlist_video: playlist to video join"]
    D --> E["dbt Gold<br/>prod_cod_zom_video_data_agg: reporting table"]

    G["GitHub Actions<br/>weekly cron + manual dispatch"] -.dbt run / dbt test.-> C
    G -.-> D
    G -.-> E
    H["Apache Airflow 3 (Docker)<br/>dbt_databricks_weekly DAG"] -.Bronze, Silver, Gold, test.-> C
    H -.-> D
    H -.-> E

    style A fill:#e8e8e8,stroke:#888,color:#111
    style B fill:#cd7f32,stroke:#8a5522,color:#fff
    style C fill:#c0c0c0,stroke:#888,color:#111
    style D fill:#c0c0c0,stroke:#888,color:#111
    style E fill:#ffd700,stroke:#b8960b,color:#111
    style G fill:#e8e8e8,stroke:#888,color:#111
    style H fill:#e8e8e8,stroke:#888,color:#111
```

## Tech stack

| Area | Tools |
|------|-------|
| Compute and storage | Databricks, Delta Lake, Unity Catalog, Databricks SQL warehouse |
| Ingestion | PySpark, YouTube Data API v3 |
| Transformation | dbt (`dbt-databricks` adapter), `dbt_utils` |
| Orchestration | GitHub Actions, Apache Airflow 3.4.1 |
| Infrastructure | Docker, Docker Compose, Postgres 16 (Airflow metadata database) |
| Local environment | Python 3.12, uv, Databricks Connect |

## How the pipeline works

### 1. Ingestion: YouTube Data API v3 to Delta Lake

A PySpark notebook on Databricks compute calls the [YouTube Data API v3](https://developers.google.com/youtube/v3) in four steps:

1. `GET /youtube/v3/channels` (`part=contentDetails`) resolves the channel's uploads playlist from `relatedPlaylists.uploads`.
2. `GET /youtube/v3/playlists` (`part=snippet,contentDetails`) lists every playlist on the channel, 50 results per page, following `pageToken`.
3. `GET /youtube/v3/playlistItems` (`part=snippet,contentDetails`) runs once per playlist, also paginated, and returns each video's ID, position and the time it was added.
4. `GET /youtube/v3/videos` (`part=snippet,contentDetails,statistics`) fetches title, duration, view, like and comment counts, tags and other details. Video IDs are sent in batches of 50, the API's maximum per request.

The notebook flattens each nested JSON response against an explicit PySpark `StructType` schema, stamps every row with `ingested_at`, and appends it (`.write.format("delta").mode("append")`) to three Unity Catalog tables:

| Table | Grain | Contents |
|-------|-------|----------|
| `youtube.playlists` | One row per playlist per load | Title, description, item count, channel |
| `youtube.videos` | One row per video per load | Statistics, duration, tags, channel |
| `youtube.playlist_videos` | One row per playlist item per load | Playlist-to-video link plus video attributes |

Because the raw tables are append-only, they keep the history of every load, and deduplication happens in dbt. The ingestion notebook runs inside the Databricks workspace and is not part of this repository.

### 2. Transformation: dbt medallion layers

| Layer | Schema suffix | Materialization | Models | Logic |
|-------|--------|-----------------|--------|-------|
| Bronze | `_bronze` | view | `stg_playlist`, `stg_videos`, `stg_playlist_videos` | Column selection over the raw sources. `stg_playlist` and `stg_videos` keep only the latest row per ID by `ingested_at`. `stg_videos` also filters to titles containing "zombie". |
| Silver | `_silver` | view | `int_playlist_video` | Joins playlist items to playlists and videos, builds a `playlist_video_id` key, and labels items with no matching playlist as `Cod Zombies: No Playlist Found`. |
| Gold | `_gold` | table | `prod_cod_zom_video_data_agg` | One row per playlist with total views, likes, comments and videos, plus the first and latest publish dates, filtered to Zombies-related content. |

Bronze and Silver are views, so they always reflect the latest raw data and cost no storage. Gold is a table, so reporting queries read precomputed results. The model code and run instructions are in [dbt_project/](dbt_project/README.md).

### 3. Data quality

- `unique` and `not_null` tests on the primary keys of `stg_playlist` (`playlist_id`) and `stg_videos` (`video_id`). These tests also confirm that the deduplication logic works.
- The `youtube.playlist_videos` source declares `ingested_at` as its `loaded_at_field`, ready for `dbt source freshness` checks.
- Every scheduled run executes `dbt test` after the models build, and a test failure fails the run.

### 4. Orchestration

The pipeline has two schedulers. Both run the same dbt project against the same `prod` target.

GitHub Actions ([.github/workflows/dbt_scheduled_run.yml](.github/workflows/dbt_scheduled_run.yml)) runs every Sunday at 00:00 UTC and can also be started by hand with `workflow_dispatch`. It installs `dbt-databricks`, runs `dbt deps`, `dbt run` and `dbt test`, and reads the Databricks connection from repository secrets.

Apache Airflow ([airflow/](airflow/README.md)) runs the `dbt_databricks_weekly` DAG every Sunday at 05:00 UTC. It runs each layer as a separate task (`dbt deps`, Bronze, Silver, Gold, then `dbt test`), so a failure points directly at the layer that broke. Tasks retry once after five minutes, a run times out after two hours, and only one run can be active at a time. dbt is installed in its own virtual environment inside the Airflow image, so its dependencies cannot conflict with Airflow's.

## Repository layout

```text
.
├── .github/workflows/
│   └── dbt_scheduled_run.yml   # weekly dbt run + test on GitHub Actions
├── airflow/
│   ├── dags/
│   │   ├── dbt_databricks_weekly.py   # production DAG: Bronze, Silver, Gold, test
│   │   ├── hello_pipeline.py          # TaskFlow example DAG
│   │   └── pipeline_test.py           # ETL pattern example (retries, failure callback)
│   ├── Dockerfile               # Airflow 3.4.1 image with dbt in an isolated venv
│   └── docker-compose.yaml      # Postgres, API server, scheduler, DAG processor, triggerer
├── dbt_project/
│   ├── models/
│   │   ├── Bronze/              # sources and staging views
│   │   ├── Silver/              # intermediate join model
│   │   └── Gold/                # reporting table
│   ├── ci/profiles.yml          # env-var-driven Databricks profile used by CI and Airflow
│   ├── macros/
│   ├── seeds/                   # seed data for the sandbox exercise
│   └── sandbox/                 # dbt Jaffle Shop tutorial, not part of this pipeline
└── pyproject.toml               # local Python environment (uv + Databricks Connect)
```

## Getting started

### Prerequisites

- A Databricks workspace with Unity Catalog and a SQL warehouse
- The raw `youtube` tables loaded by the ingestion notebook
- Python 3.11 or later with `dbt-databricks` installed
- Docker Desktop, to run Airflow locally

### Configure the Databricks connection

dbt reads its connection details from environment variables (see [dbt_project/ci/profiles.yml](dbt_project/ci/profiles.yml)):

| Variable | Description |
|----------|-------------|
| `DBT_DATABRICKS_HOST` | Workspace hostname |
| `DBT_DATABRICKS_HTTP_PATH` | HTTP path of the SQL warehouse |
| `DBT_DATABRICKS_TOKEN` | Personal access token |
| `DBT_DATABRICKS_CATALOG` | Unity Catalog catalog |
| `DBT_DATABRICKS_SCHEMA` | Base schema. dbt builds each layer in `<schema>_bronze`, `<schema>_silver` and `<schema>_gold` |

The GitHub Actions workflow reads these values from repository secrets with the same names.

### Run dbt

```bash
cd dbt_project
dbt deps
dbt build --profiles-dir ./ci --target prod
```

To build a single layer, select it by tag:

```bash
dbt build --profiles-dir ./ci --target prod --select tag:gold
```

### Run Airflow

See [airflow/README.md](airflow/README.md).

## Known limitations

- The ingestion notebook lives in the Databricks workspace, not in this repository, and runs separately from both schedulers.
- Zombies content is identified by keyword matching on titles and descriptions. The Gold filter also matches descriptions containing "EE", which picks up common words such as "see" and "week", so some unrelated videos can end up in the totals.
- GitHub Actions and Airflow run the same models on the same day. In practice only one of them needs to be enabled.

## License

Released under the [MIT License](LICENSE).
