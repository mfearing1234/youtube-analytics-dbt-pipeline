# dbt_project — YouTube medallion pipeline

dbt project that transforms raw YouTube data (playlists, videos, playlist-video
relationships) into aggregated, reporting-ready tables in Databricks, following a
Bronze / Silver / Gold medallion architecture. Currently scoped to Call of Duty
Zombies content.

## Models

- **Bronze** (`models/Bronze/`) — staging views over the raw `youtube` source
  tables (`stg_playlist`, `stg_playlist_videos`, `stg_videos`)
- **Silver** (`models/Silver/`) — `int_playlist_video` joins playlists to videos
- **Gold** (`models/Gold/`) — `prod_cod_zom_video_data_agg`, an aggregated table
  of per-video engagement metrics (views, likes, comments, etc.)

Schema/materialization config for each layer lives in [dbt_project.yml](dbt_project.yml).

## Setup

1. Configure a Databricks connection in `~/.dbt/profiles.yml` (see
   [ci/profiles.yml](ci/profiles.yml) for the expected shape — locally you can use
   token auth directly instead of env vars).
2. Install dependencies:
   ```bash
   dbt deps
   ```
3. Build:
   ```bash
   dbt build
   ```

## Testing

Model-level tests are defined alongside each model's `.yml` file. Run with:
```bash
dbt test
```

CI runs `dbt run` + `dbt test` against prod weekly (see
[../.github/workflows/dbt_scheduled_run.yml](../.github/workflows/dbt_scheduled_run.yml)).
