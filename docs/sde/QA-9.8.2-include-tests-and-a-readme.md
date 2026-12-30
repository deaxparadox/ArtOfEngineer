<a id="topic-9-8-2"></a>
# 9.8.2 Include tests and a README

A reviewer runs Acme's example and sees four dispatch facts in the warehouse. That is useful evidence for one clean run. The harder question is what happens when the next input is incomplete or a delayed retry tries to publish an older result. Acme wants another engineer to reproduce the answer from a fresh workspace.

## 9.8.2.1 Test the promises a reader relies on

The [project from 9.8.1](QA-9.8.1-build-source-parquet-transform-warehouse-with-airflow.md#topic-9-8-1) serves one active report revision per day. A readable Parquet file can still be missing deliveries. A task can fail after it has already written data. The tests therefore compare the contents of the artifacts and query the stored reports and facts at each boundary.

| Situation | Observation checked |
| --- | --- |
| Corrected revision arrives | Bronze keeps both `e1` deliveries, curated Parquet keeps one fact, and the missing wait stays null |
| Revision 2 is retried | The same files are reused, one warehouse release exists, and four facts remain |
| Revision 1 retries after revision 2 | Revision 2 still supplies the active report |
| Manifest is absent or counts disagree | The pipeline refuses the build |
| Two deliveries disagree under one event ID | Transformation fails on that ID |
| A warehouse constraint rejects a prepared revision | Its publication and facts are absent after rollback and the earlier report remains visible |
| Revision 3 contains an unknown device code | Airflow completes landing, fails transformation, and blocks the publish task |

The [test suite](code/9.8.1/test_dispatch_project.py) uses Python's `unittest`. A **fixture** is the controlled data and resources a test starts with. Each case uses a fresh temporary workspace, so a test cannot pass merely because another case left a correct report behind. The local Airflow case stores its metadata in a separate SQLite file from the source and from the warehouse.

## 9.8.2.2 Drive the failure past the point where a partial write could escape

The rollback case first publishes revision 1. It prepares revision 2, then deliberately changes one curated wait to `-1` in a separate Parquet file. The test passes that file directly to the warehouse loader. This puts the bad value at the destination so the test exercises the database transaction even though the normal transformation would reject it earlier.

```python
with self.assertRaises(duckdb.ConstraintException):
    publish(self.root, manifest, invalid)
self.assertEqual(rows_in_report(self.root), before)
```

The `assertRaises` context checks that `publish` raises the expected database exception. The loader inserts the revision's publication record before it attempts the facts. The negative wait violates a database constraint on those facts. The transaction exits without committing. When the test reopens the database, the report still matches revision 1. It separately checks that revision 2 has neither a publication row nor any facts. Checking only the visible report could miss orphaned data behind the current pointer.

The Airflow case checks a different boundary. It starts with revision 2 active and runs revision 3, a sealed fixture containing device code `X99`. Airflow succeeds in selecting and landing that revision, then fails `validate_and_transform`. The suite reads the disposable Airflow metadata and checks that `publish_report` is marked `upstream_failed`, meaning one of its prerequisites failed. It then queries the warehouse independently to verify that revision 2 is still visible and revision 3 has neither a publication row nor stored facts.

## 9.8.2.3 Give another engineer a way to reproduce the evidence

The [project README](code/9.8.1/README.md) specifies how to install the verified versions, how to run the integration case and suite, and what output to query. It locates bronze and curated artifacts, the warehouse, and the Airflow run log. To inspect a completed example, give the runner a fresh directory with `--workspace`. Without that flag, the program owns a disposable workspace and removes its files after the run.

The successful run verified five bronze deliveries, four curated facts, and the two expected report rows in DuckDB. The seven-test suite passed, including the separate Airflow failure case. These checks use real SQLite, Parquet, DuckDB, and Airflow components in one local fixture. Their scope is the dispatch contract and its failure boundaries. Multi-worker behavior and production-scale queries require evidence from the corresponding deployment.

## 9.8.2.4 Try it yourself

A reviewer proposes asserting only that the Airflow run for revision 3 failed. What defect could pass that test? Which observations would rule it out?

<details>
<summary>Worked answer</summary>

The loader could publish part of revision 3 and fail afterward. The Airflow run would still be marked failed. Inspect the downstream task state to see whether publication was attempted. Then independently query the warehouse and check that the old revision is still active and that the rejected revision left no publication or facts. The worker status and the stored state provide different evidence.

</details>

A reproducible pipeline gives its reader both the published result and a way to see what stayed visible when a run failed. Keep those checks with the project so the next change can be evaluated against the same evidence.

## Sources

- [Python 3.13 unittest](https://docs.python.org/3.13/library/unittest.html). Describes test fixtures, expected exceptions, and assertions.
- [Apache Airflow 3.1.8, Testing a Dag](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/dags.html#testing-a-dag). Documents the single-run harness used for the integration check.
- [Apache Airflow 3.1.8, Tasks](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/tasks.html). Describes downstream task states and failures.
- [DuckDB 1.4, Transaction Management](https://duckdb.org/docs/1.4/sql/statements/transactions). Documents transaction commit and rollback.

Verified on: 2026-12-30
