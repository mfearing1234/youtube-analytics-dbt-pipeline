# Local Airflow 3.4.1

- Start:  `docker compose up -d`   (or run `.\start.ps1`)
- UI:     http://localhost:8080  — login `airflow` / `airflow`
- Stop:   `docker compose down`  (add `-v` to wipe the database)
- Logs:   `docker compose logs -f airflow-scheduler`
- Add pipelines: drop `.py` files in `dags/` (see `hello_pipeline.py`)
- Extra Python packages: set `_PIP_ADDITIONAL_REQUIREMENTS` in `.env` (quick) or build a custom image (production)
- Local-dev only: simple auth + default password; do not expose port 8080.
