# Data Engineering

A YouTube analytics pipeline built with **dbt** and **Databricks**, using a medallion
(Bronze / Silver / Gold) architecture to track channel activity for Call of Duty
Zombies content — playlists, videos, and per-video engagement metrics.

## Architecture

```
YouTube data API  -->  raw tables (youtube schema)
                              |
                        dbt (Bronze)   staging views, one per source table
                              |
                        dbt (Silver)   playlist/video joins, business logic
                              |
                        dbt (Gold)     aggregated tables for reporting
```

| Layer  | Materialization | Purpose                                            |
|--------|------------------|-----------------------------------------------------|
| Bronze | views            | 1:1 staged copies of the raw `youtube` source tables |
| Silver | views            | Joins playlists to videos, applies business logic    |
| Gold   | tables           | Aggregated, reporting-ready tables                   |

See [dbt_project/](dbt_project/) for the models, and
[dbt_project/README.md](dbt_project/README.md) for how to run it.

## Stack

- **dbt** (Fusion engine) for transformation, testing, and documentation
- **Databricks** (SQL warehouse) as the compute/storage layer
- **GitHub Actions** for scheduled orchestration ([.github/workflows/dbt_scheduled_run.yml](.github/workflows/dbt_scheduled_run.yml)) — runs `dbt run` + `dbt test` weekly against prod
- **uv** for local Python environment management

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
