from collections import Counter

import pendulum
from airflow.exceptions import AirflowFailException
from airflow.sdk import dag, get_current_context, task
from airflow.timetables.base import TimeRestriction
from airflow.timetables.interval import CronDataIntervalTimetable

DAY = pendulum.datetime(2026, 12, 28, tz="UTC")
MANIFEST = "dispatch-2026-12-28-r2"
EVENTS = (("e1", "A"), ("e2", "B"), ("e3", "A"), ("e8", "B"))


@dag(
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone="UTC"),
    start_date=DAY,
    catchup=False,
)
def daily_dispatch():
    @task
    def select_manifest():
        context = get_current_context()
        start = context["data_interval_start"]
        end = context["data_interval_end"]
        if start != DAY or end != DAY.add(days=1):
            raise AirflowFailException("This fixture has no sealed input for the interval")
        return {"day": start.to_date_string(), "manifest": MANIFEST, "expected": 4}

    @task
    def summarize(selection):
        if selection["manifest"] != MANIFEST:
            raise AirflowFailException("Unknown manifest")
        totals = Counter(site for _, site in EVENTS)
        return {"day": selection["day"], "site_counts": dict(totals)}

    @task
    def check_report(selection, report):
        if selection["day"] != report["day"]:
            raise AirflowFailException("Report interval differs from the selected interval")
        if sum(report["site_counts"].values()) != selection["expected"]:
            raise AirflowFailException("Report count differs from the manifest")
        print("Validated report:", report)
        return report

    selection = select_manifest()
    check_report(selection, summarize(selection))


dispatch_dag = daily_dispatch()

if __name__ == "__main__":
    end = DAY.add(days=1)
    schedule = dispatch_dag.timetable.next_dagrun_info(
        last_automated_data_interval=None,
        restriction=TimeRestriction(earliest=DAY, latest=DAY, catchup=True),
    )
    assert schedule.logical_date == DAY
    assert schedule.run_after == end
    assert schedule.data_interval.start == DAY and schedule.data_interval.end == end
    print("Scheduled interval:", schedule.data_interval)

    # dag.test infers a manual interval from the supplied logical date in 3.1.8.
    run = dispatch_dag.test(logical_date=end, run_after=end)
    assert run.state == "success"
    assert run.data_interval_start == DAY
    assert run.data_interval_end == DAY.add(days=1)
