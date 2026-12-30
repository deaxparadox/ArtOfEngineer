import os
from dataclasses import asdict
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.exceptions import AirflowFailException
from airflow.sdk import dag, get_current_context, task
from airflow.timetables.interval import CronDataIntervalTimetable

from dispatch_pipeline import DataQualityError, Manifest, extract, publish, select_manifest, transform


@dag(
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 12, 28, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=2)},
)
def acme_dispatch_warehouse():
    @task
    def pin_input():
        context = get_current_context()
        start = context["data_interval_start"]
        end = context["data_interval_end"]
        if start is None or end != start.add(days=1) or start != start.start_of("day"):
            raise AirflowFailException("Expected a daily interval starting at midnight UTC")
        revision = context["dag_run"].conf.get("revision", 2)
        try:
            manifest = select_manifest(Path(os.environ["ACME_PROJECT_ROOT"]), start.to_date_string(), revision)
        except DataQualityError as error:
            raise AirflowFailException(str(error)) from error
        return asdict(manifest)

    @task
    def land_parquet(selection):
        root = Path(os.environ["ACME_PROJECT_ROOT"])
        try:
            return str(extract(root, Manifest(**selection)))
        except DataQualityError as error:
            raise AirflowFailException(str(error)) from error

    @task
    def validate_and_transform(selection, bronze):
        root = Path(os.environ["ACME_PROJECT_ROOT"])
        try:
            return str(transform(root, Manifest(**selection), Path(bronze)))
        except DataQualityError as error:
            raise AirflowFailException(str(error)) from error

    @task
    def publish_report(selection, curated):
        root = Path(os.environ["ACME_PROJECT_ROOT"])
        try:
            return publish(root, Manifest(**selection), Path(curated))
        except DataQualityError as error:
            raise AirflowFailException(str(error)) from error

    selection = pin_input()
    bronze = land_parquet(selection)
    curated = validate_and_transform(selection, bronze)
    publish_report(selection, curated)


dispatch_dag = acme_dispatch_warehouse()
