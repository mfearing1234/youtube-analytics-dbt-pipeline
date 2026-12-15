# dbt project: YouTube medallion models

This dbt project turns raw YouTube data on Databricks into a reporting table. The data covers playlists, videos and playlist items, and the models are organized into Bronze, Silver and Gold layers. They are currently scoped to Call of Duty Zombies content. For the overall architecture and the ingestion step, see the [main README](../README.md).

## Lineage

```mermaid
flowchart LR
    s1[(youtube.playlists)] --> b1[stg_playlist]
    s2[(youtube.videos)] --> b2[stg_videos]
    s3[(youtube.playlist_videos)] --> b3[stg_playlist_videos]
    b1 --> i[int_playlist_video]
    b2 --> i
    b3 --> i
    i --> g[prod_cod_zom_video_data_agg]
```

## Models

### Bronze (`models/Bronze/`, views, tag `bronze`)

| Model | Grain | Notes |
|-------|-------|-------|
| `stg_playlist` | One row per playlist | Keeps the most recently ingested row per `playlist_id` |
| `stg_videos` | One row per video | Keeps the most recently ingested row per `video_id` and filters to titles containing "zombie" |
| `stg_playlist_videos` | One row per playlist item per load | Selects playlist membership, video attributes and statistics |

The sources are declared in [models/Bronze/_sources.yml](models/Bronze/_sources.yml). The raw tables are append-only, so the staging models use `QUALIFY ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ingested_at DESC) = 1` to return the current state of each entity.

### Silver (`models/Silver/`, views, tag `silver`)

`int_playlist_video` has one row per playlist item. It left-joins `stg_playlist_videos` to `stg_playlist` and `stg_videos`, builds a `playlist_video_id` key from the playlist and video IDs, and prefixes playlist and video columns to keep the names unambiguous. Items with no matching playlist get the title `Cod Zombies: No Playlist Found`.

### Gold (`models/Gold/`, table, tag `gold`)

`prod_cod_zom_video_data_agg` has one row per playlist title, with:

| Column | Description |
|--------|-------------|
| `playlist_title` | Playlist the videos belong to |
| `total_views` | Sum of video view counts |
| `total_likes` | Sum of video like counts |
| `total_comments` | Sum of video comment counts |
| `total_videos` | Number of videos |
| `latest_video_published_at` | Most recent video publish timestamp |
| `earliest_video_published_at` | Earliest video publish date |

Rows are kept when the video or playlist title or description mentions zombies, or when the video description mentions an Easter egg ("EGG" or "EE").

Each layer's schema, materialization and tag are set in [dbt_project.yml](dbt_project.yml).

## Setup

1. Set the Databricks connection variables listed in the [main README](../README.md#configure-the-databricks-connection). [ci/profiles.yml](ci/profiles.yml) reads them through `env_var()`. For local development you can also define a `youtube` profile in `~/.dbt/profiles.yml`.
2. Install packages (`dbt_utils`):

   ```bash
   dbt deps
   ```

3. Build and test all models:

   ```bash
   dbt build --profiles-dir ./ci --target prod
   ```

## Common commands

Build one layer:

```bash
dbt build --profiles-dir ./ci --target prod --select tag:silver
```

Build a model and everything downstream of it:

```bash
dbt build --profiles-dir ./ci --target prod --select stg_videos+
```

Run tests only:

```bash
dbt test --profiles-dir ./ci --target prod
```

Generate and serve the documentation site:

```bash
dbt docs generate --profiles-dir ./ci --target prod && dbt docs serve
```

## Testing

Tests are defined in each model's `.yml` file. The primary keys of `stg_playlist` and `stg_videos` have `unique` and `not_null` tests, which also verify the deduplication. Both the GitHub Actions workflow ([../.github/workflows/dbt_scheduled_run.yml](../.github/workflows/dbt_scheduled_run.yml)) and the Airflow DAG ([../airflow/dags/dbt_databricks_weekly.py](../airflow/dags/dbt_databricks_weekly.py)) run `dbt test` after every weekly build.

## Other folders

- `macros/`: `cents_to_dollars`, a cross-database macro with adapter-specific implementations through `adapter.dispatch`
- `seeds/Test_seeds/`: CSV data for the sandbox exercise
- `sandbox/`: dbt's Jaffle Shop tutorial, kept for reference and not part of this pipeline (see [sandbox/README.md](sandbox/README.md))
