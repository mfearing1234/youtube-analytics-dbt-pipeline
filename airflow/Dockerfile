FROM apache/airflow:3.4.1

# dbt lives in its own virtualenv so its dependencies never clash with Airflow's
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-databricks
