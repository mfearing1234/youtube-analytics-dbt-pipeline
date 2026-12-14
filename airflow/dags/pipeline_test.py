from datetime import datetime, timedelta
import logging
import pendulum
import logging
from airflow.sdk import dag, task
log = logging.getLogger(__name__)


def notify_failure(context):
    print(f"Task {context['task_instance'].task_id} failed. Sending notification...")
    ti = context['task_instance']
    print(f"Task {ti.task_id} failed at {ti.end_date}.")
    log.error(f"Task {ti.task_id} failed at {ti.end_date}.")


@dag(
    dag_id="sales_daily_etl",
    schedule="0 6 * * *",                       # 6am UTC daily
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,                           # no overlapping runs
    dagrun_timeout=timedelta(hours=2),
    default_args={
        "owner": "data-eng",
        "retries": 3,
        "retry_delay": timedelta(minutes=5),
        "retry_exponential_backoff": True,
        "on_failure_callback": notify_failure,
    },
    tags=["sales", "etl"],
    doc_md=__doc__,
)

def sales_daily_etl():
    @task(task_id = "extract_sales_data")
    def extract(logical_date=None) -> str:
        # Pull only this run's window so reruns are idempotent
        path = f"/tmp/sales_{logical_date:%Y%m%d}.parquet"
        log.info("Extracting to %s", path)
        return path                              # pass a path, not the data

    @task(task_id = "transform_sales_data")
    def transform(path: str) -> str:
        log.info("Transforming %s", path)
        return path.replace(".parquet", "_clean.parquet")

    @task(task_id = "load_sales_data")
    def load(path: str) -> None:
        log.info("Loading %s (use MERGE/upsert so reruns don't duplicate)", path)

    load(transform(extract()))


sales_daily_etl()
