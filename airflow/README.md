# Airflow orchestration

This folder holds a local Apache Airflow 3.4.1 deployment on Docker Compose that orchestrates the dbt models in [../dbt_project](../dbt_project/README.md) against Databricks.

## Services

[docker-compose.yaml](docker-compose.yaml) runs Airflow with the `LocalExecutor` and these containers:

| Service | Role |
|---------|------|
| `postgres` | Postgres 16 metadata database |
| `airflow-init` | Runs `airflow db migrate` once before the other services start |
| `airflow-apiserver` | Web UI and REST API on port 8080 |
| `airflow-scheduler` | Schedules and queues tasks |
| `airflow-dag-processor` | Parses DAG files |
| `airflow-triggerer` | Runs deferred tasks |

The image comes from [Dockerfile](Dockerfile). It extends `apache/airflow:3.4.1` and installs `dbt-databricks` in a separate virtual environment (`/home/airflow/dbt_venv`), so dbt's dependencies never conflict with Airflow's. The dbt project is mounted into the containers at `/opt/airflow/dbt_project`.

## DAGs

| DAG | Schedule | Purpose |
|-----|----------|---------|
| `dbt_databricks_weekly` ([dags/dbt_databricks_weekly.py](dags/dbt_databricks_weekly.py)) | Sundays 05:00 UTC | The production pipeline: `dbt deps`, then Bronze, Silver and Gold models, then `dbt test` |
| `hello_pipeline` ([dags/hello_pipeline.py](dags/hello_pipeline.py)) | Daily | Minimal TaskFlow extract, transform and load example |
| `sales_daily_etl` ([dags/pipeline_test.py](dags/pipeline_test.py)) | Daily 06:00 UTC | ETL pattern example with exponential-backoff retries, a failure callback and date-partitioned file paths |

`dbt_databricks_weekly` runs each medallion layer as its own task, so the Airflow UI shows which layer failed and you can rerun from that point. It retries each task once after five minutes, times out after two hours, and allows only one active run. dbt's logs and compiled output go to `/tmp` so they stay out of the mounted project folder.

## Configuration

Create `airflow/.env` (it is ignored by git) with:

```dotenv
AIRFLOW_JWT_SECRET=<random string>
AIRFLOW_API_SECRET=<random string>

DBT_DATABRICKS_HOST=<workspace hostname>
DBT_DATABRICKS_HTTP_PATH=<SQL warehouse HTTP path>
DBT_DATABRICKS_TOKEN=<personal access token>
DBT_DATABRICKS_CATALOG=<catalog>
DBT_DATABRICKS_SCHEMA=<base schema>
```

To add Python packages quickly, set `_PIP_ADDITIONAL_REQUIREMENTS` in `.env`. For anything permanent, add them to the Dockerfile.

## Usage

| Task | Command |
|------|---------|
| Start | `docker compose up -d` (or `.\start.ps1` / `start_airflow.bat` on Windows) |
| Rebuild the image after Dockerfile changes | `docker compose up -d --build` (or `rebuild_airflow.bat`) |
| Stop | `docker compose down` (or `stop_airflow.bat`) |
| Stop and wipe the metadata database | `docker compose down -v` |
| Follow scheduler logs | `docker compose logs -f airflow-scheduler` |

The UI is at http://localhost:8080 (login `airflow` / `airflow`). To add a pipeline, put a `.py` file in `dags/`; the DAG processor picks it up automatically.

## Security note

This setup is for local development only. It uses simple auth with default credentials, so do not expose port 8080 to a network.
