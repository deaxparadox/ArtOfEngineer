<a id="topic-9-5-1"></a>
# 9.5.1 Airflow DAGs

Acme wants the previous day's dispatch counts ready every morning. Its first script calls an export reader, runs the aggregation, and prints a report. When a scanner's export is late, the script can still produce a plausible total. The team needs to know which day the run intended to process, which inputs it chose, and which step failed before the result reached the dashboard.

## 9.5.1.1 Give each step an observable outcome

**Orchestration** coordinates work across steps that have dependencies. In Apache Airflow, a **DAG**, or directed acyclic graph, describes the workflow. The arrows have a direction, and following them cannot lead back to the same task. A **task** is a unit of work such as selecting a sealed export. A **DAG run** is one execution of the graph, and a **task instance** is a particular task in a particular run. Acme can therefore inspect the status of the 28 December validation independently of the same task on the 29th.

Acme's first step selects a **manifest**, a small record identifying the input and its expected coverage. The lab's manifest identifies a sealed revision of the event data and supplies an expected count. The second step counts the events by site. The third checks the result against the selected day and count. Keeping these steps separate gives the on-call engineer a place to look for a missing source, a compute failure, or a discrepancy.

```text
select_manifest -> summarize -> check_report
       |                            ^
       +----------------------------+
```

The last step needs the manifest as well as the report. With Airflow's **TaskFlow** decorators, using a task's result as an argument declares a dependency. This excerpt is the graph declaration inside the decorated function.

```python
selection = select_manifest()
check_report(selection, summarize(selection))
```

During DAG construction, `select_manifest()` creates a reference to a task result. It does not load the manifest. At run time, Airflow passes these small results between tasks using **XCom**, short for cross-communication. The result handed to `summarize` includes a day and manifest ID. The result handed back includes two site counts. For a large export, put the data in shared storage and pass a locator and version. Workers may run on different machines, so a path on one worker's local disk is insufficient as a handoff.

## 9.5.1.2 Give each run a time interval

Airflow's scheduler determines when tasks are eligible to run. An **executor** arranges their execution, whether in local processes or via a worker system. The **timetable** determines which intervals should get runs and when those runs become eligible. This example uses an explicit daily data interval timetable in Coordinated Universal Time (UTC).

```python
@dag(
    schedule=CronDataIntervalTimetable("0 0 * * *", timezone="UTC"),
    start_date=DAY,
    catchup=False,
)
```

The cron expression means midnight every day. For the scheduled interval for 28 December, the **data interval** starts at midnight on the 28th and ends at midnight on the 29th. Its **logical date** is the start of that interval. The timetable marks the run eligible at the end. A scheduler busy at midnight might start the tasks later. The task obtains the interval from `get_current_context()`, so a start at 00:17 still processes the 28th. The interval includes its start and excludes its end, as in [9.1.3 Batch vs streaming](QA-9.1.3-batch-vs-streaming.md#topic-9-1-3).

A schedule supplies a time boundary. It needs a separate readiness decision for the data, such as checking that a producer sealed its manifest. The fixture fails if the requested interval has no matching manifest. A production DAG can wait for the producer or fail and surface the missing input. Here `catchup=False` means the scheduler does not automatically create runs for all missed historical intervals when it resumes. Rebuilding selected intervals is a separate operation. [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3)

## 9.5.1.3 Check the interval and run the graph

Run [daily_dispatch_dag.py](code/9.5.1/daily_dispatch_dag.py) using the [Airflow lab setup](code/README.md#run-9-5). It was tested with Python 3.13.11 and Airflow 3.1.8. The script first asks the timetable for the scheduled interval and checks logical date, boundaries, and eligibility time. It then runs Airflow's single-run test against a disposable metadata database. In this version `dag.test()` infers a manual interval from its supplied logical date. Supplying midnight on the 29th makes this timetable infer the 28th's completed interval, which the script asserts. The manual test's logical date and the scheduled run's logical date thus differ even though they cover the same data.

The verified execution selected revision `dispatch-2026-12-28-r2`, then passed A=2 and B=2 to the final check. That task checked the date and the manifest's total of four. The test ran the actual decorated tasks and their handoffs locally. A separate run for the unsealed 29 December interval failed at manifest selection and left both downstream tasks in `upstream_failed`. A production system also needs to verify source coverage and eventual publication. A matching count alone can miss a duplicate paired with a missing record. See [9.3.4 Validation with Pydantic and pandera](QA-9.3.4-validation-with-pydantic-and-pandera-concept.md#topic-9-3-4).

## 9.5.1.4 Try it yourself

The scheduled run for 28 December starts at 00:17 UTC on 29 December. An engineer replaces `data_interval_start` with today's date on the worker. Which manifest could the task select, and what should happen if the 28 December manifest is missing?

<details>
<summary>Worked answer</summary>

The worker's date would be 29 December. It might ask for the next day's manifest, or read a partial export for that date. Use the interval selected by the timetable, which still begins on the 28th. If that day's manifest is missing, the task should visibly wait or fail according to the readiness policy. The dependent aggregation and check require that selection to succeed.

</details>

The DAG can tell when a task is ready and record its result. Once a task writes to storage, the write has to remain safe even when the worker loses its acknowledgement. [9.5.2 Idempotent tasks and retries](QA-9.5.2-idempotent-tasks-and-retries.md#topic-9-5-2)

## 9.5.1.5 Complete runnable example

```python file=daily_dispatch_dag.py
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
```

## Sources

- [Apache Airflow 3.1.8 Dags](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/dags.html). Describes DAGs, dependency declarations, and the single-run test.
- [Apache Airflow 3.1.8 Dag Runs](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/dag-run.html). Explains run identity, data intervals, logical dates, and catchup.
- [Apache Airflow 3.1.8 Timetables](https://airflow.apache.org/docs/apache-airflow/3.1.8/authoring-and-scheduling/timetable.html). Explains the behavior of cron data interval timetables.
- [Apache Airflow 3.1.8 XComs](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/xcoms.html). Describes task-result transport and the intended payload size.

Verified on: 2026-12-30
