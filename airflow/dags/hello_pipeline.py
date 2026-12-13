from datetime import datetime

from airflow.sdk import dag, task


@dag(schedule="@daily", start_date=datetime(2026, 1, 1), catchup=False, tags=["example"])
def hello_pipeline():
    @task
    def extract():
        return [1, 2, 3, 4, 5]

    @task
    def transform(values):
        return [v * 10 for v in values]

    @task
    def load(values):
        print(f"Loaded {len(values)} rows: {values}")

    load(transform(extract()))


hello_pipeline()
