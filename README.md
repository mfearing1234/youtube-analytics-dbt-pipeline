# Data Engineering

A YouTube analytics pipeline built with **Databricks** and **dbt**, using a medallion
(Bronze / Silver / Gold) architecture to track channel activity for Call of Duty
Zombies content — playlists, videos, and per-video engagement metrics.

## Pipeline walkthrough

```mermaid
flowchart TD
    A[YouTube Data API v3<br/>channels · playlists · playlistItems · videos] -->|PySpark notebook<br/>runs in Databricks| B[("Delta tables — youtube schema<br/>playlists · videos · playlist_videos")]
    B --> C["dbt Bronze<br/>staging views (1:1 with sources)"]
    C --> D["dbt Silver<br/>int_playlist_video — joins & business logic"]
    D --> E["dbt Gold<br/>prod_cod_zom_video_data_agg — reporting table"]

    G["GitHub Actions<br/>weekly cron + workflow_dispatch"] -.dbt run / dbt test.-> C
    G -.-> D
    G -.-> E

    style A fill:#e8e8e8,stroke:#888,color:#111
    style B fill:#cd7f32,stroke:#8a5522,color:#fff
    style C fill:#c0c0c0,stroke:#888,color:#111
    style D fill:#c0c0c0,stroke:#888,color:#111
    style E fill:#ffd700,stroke:#b8960b,color:#111
    style G fill:#e8e8e8,stroke:#888,color:#111
```

### 1. Ingestion — YouTube Data API v3 → Databricks

A PySpark notebook running on Databricks compute pulls channel activity directly
from the [YouTube Data API v3](https://developers.google.com/youtube/v3):

1. **Resolve the uploads playlist** — `GET /youtube/v3/channels` (`part=contentDetails`)
   for the target channel ID returns its `relatedPlaylists.uploads` playlist.
2. **List playlists** — `GET /youtube/v3/playlists` (`part=snippet,contentDetails`),
   paginated 50 results at a time via `pageToken`, to get every playlist on the channel.
3. **List playlist items** — `GET /youtube/v3/playlistItems` (`part=snippet,contentDetails`)
   per playlist, again paginated, to get each video's ID, position, and add timestamp.
4. **Fetch video details** — `GET /youtube/v3/videos` (`part=snippet,contentDetails,statistics`),
   batched up to 50 IDs per request (the API's max), to get title, duration, view/like/comment
   counts, tags, etc. for every video collected in step 3.

Each response is flattened from YouTube's nested JSON into flat records against an explicit
PySpark `StructType` schema, stamped with an `ingested_at` timestamp, and appended
(`.write.format("delta").mode("append")`) into three Delta tables in Unity Catalog:

| Table                     | Contents                                                              |
|----------------------------|------------------------------------------------------------------------|
| `youtube.playlists`        | One row per playlist (title, description, item count, ...)            |
| `youtube.videos`           | One row per video (stats, duration, tags, ...)                        |
| `youtube.playlist_videos`  | Playlist↔video links enriched with video/playlist attributes           |

This ingestion step runs on its own in Databricks (outside of this repo's CI) — the raw
`youtube` schema is what dbt's Bronze layer treats as its source of truth.

### 2. Transformation — dbt (Bronze → Silver → Gold)

| Layer  | Materialization | Purpose                                                        |
|--------|------------------|------------------------------------------------------------------|
| Bronze | views            | 1:1 staged copies of the raw `youtube.*` tables above, with light filtering (e.g. `stg_videos` restricts to Zombies-related titles) |
| Silver | views            | `int_playlist_video` joins staged playlists, videos, and playlist-video links |
| Gold   | tables           | `prod_cod_zom_video_data_agg` — aggregated per-video engagement metrics, ready for reporting |

See [dbt_project/](dbt_project/) for the models, and
[dbt_project/README.md](dbt_project/README.md) for how to run them.

### 3. Orchestration — GitHub Actions

[.github/workflows/dbt_scheduled_run.yml](.github/workflows/dbt_scheduled_run.yml) runs every
Sunday at midnight UTC (plus on-demand via `workflow_dispatch`): it installs `dbt-databricks`,
runs `dbt deps`, then `dbt run` and `dbt test` against the Databricks SQL warehouse (`prod`
target), authenticating with workspace secrets. This keeps Bronze → Silver → Gold fresh and
tested on a schedule; the upstream API ingestion notebook is run separately in Databricks.

## Stack

- **Databricks** — compute, Unity Catalog storage, and the PySpark ingestion notebook
- **dbt** (Fusion engine) — transformation, testing, and documentation
- **GitHub Actions** — scheduled orchestration of the dbt layer
- **uv** — local Python environment management

## Repo layout

- [dbt_project/](dbt_project/) — the dbt project (models, sources, seeds, macros)
- [dbt_project/sandbox/](dbt_project/sandbox/) — an unrelated dbt tutorial exercise, kept for reference only
- [.github/workflows/](.github/workflows/) — CI/scheduling

## Running locally

```bash
cd dbt_project
dbt deps
dbt build --target prod   # requires DBT_DATABRICKS_* env vars, see ci/profiles.yml
```
