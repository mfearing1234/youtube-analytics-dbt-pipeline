from datetime import timedelta

import pendulum
from airflow.sdk import dag
from airflow.providers.standard.operators.bash import BashOperator

DBT = "/home/airflow/dbt_venv/bin/dbt"
PROJECT = "/opt/airflow/dbt_project"
# `dbt deps` has no --target-path option, so it gets a shorter flag set
DEPS_FLAGS = f"--profiles-dir {PROJECT}/ci --target prod --log-path /tmp/dbt_logs"
# keep dbt's build output out of the repo folder 
FLAGS = f"{DEPS_FLAGS} --target-path /tmp/dbt_target"
#Bronze models are run in the weekly job, so we use the prod target for them.
BRONZE_FLAGS = f"{DEPS_FLAGS} --target-path /tmp/dbt_target --select path:models/Bronze"
#Silver models are run in the daily job, so we use the dev target for them.
SILVER_FLAGS = f"{DEPS_FLAGS} --target-path /tmp/dbt_target --select path:models/Silver"
#Gold models are run in the daily job, so we use the dev target for them.
GOLD_FLAGS = f"{DEPS_FLAGS} --target-path /tmp/dbt_target --select path:models/Gold"


@dag(
    dag_id="dbt_databricks_weekly",
    schedule="0 5 * * 0",  # Sundays 05:00 UTC
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(hours=2),
    default_args={"owner": "data-eng", "retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["dbt", "databricks"],
)
def dbt_databricks_weekly():
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        task_display_name="1. Install dbt packages",
        bash_command=f"cd {PROJECT} && {DBT} deps {DEPS_FLAGS}",
    )
    dbt_run_bronze = BashOperator(
        task_id="dbt_run_bronze",
        task_display_name="2. Run models Bronze",
        bash_command=f"cd {PROJECT} && {DBT} run {BRONZE_FLAGS}",
    )
    dbt_run_silver = BashOperator(
        task_id="dbt_run_silver",
        task_display_name="2. Run models Silver",
        bash_command=f"cd {PROJECT} && {DBT} run {SILVER_FLAGS}",
    )
    dbt_run_gold = BashOperator(
        task_id="dbt_run_gold",
        task_display_name="2. Run models Gold",
        bash_command=f"cd {PROJECT} && {DBT} run {GOLD_FLAGS}",
    )
    dbt_test = BashOperator(
        task_id="dbt_test",
        task_display_name="3. Test models",
        bash_command=f"cd {PROJECT} && {DBT} test {FLAGS}",
    )

    dbt_deps >> dbt_run_bronze >> dbt_run_silver >> dbt_run_gold >> dbt_test


dbt_databricks_weekly()
