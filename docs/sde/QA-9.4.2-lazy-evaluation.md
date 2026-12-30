<a id="topic-9-4-2"></a>
# 9.4.2 Lazy evaluation

The shift lead wants the site and wait for the 09:00–09:10 window. Acme's Python code reads a Parquet dataset, filters by scan time, and selects two columns. The engineer sees three method calls and expects Spark to scan and copy a table for each one. A plan inspection shows a single read path that already knows which columns and filter it needs.

## 9.4.2.1 Describe the result before asking for rows

A Spark **DataFrame** represents data with named columns and a plan for obtaining it. A **transformation** describes another DataFrame from the one we already have. Here `filter` specifies which rows to keep, and `select` specifies the output columns. By deferring execution of those transformations until an **action** needs results, Spark can see both requests together and optimize them. This arrangement is called **lazy evaluation**.

The example writes the four canonical dispatches from [9.3 Python and data formats](README.md#topic-9-3) plus a fifth, `e9`, at 09:10. It then opens that Parquet dataset as `source`. By [the time-window rule in 9.1.3](QA-9.1.3-batch-vs-streaming.md#topic-9-1-3), minute 10 belongs to the next interval. `F.col` constructs a Spark expression referring to a column, and the comparison describes the predicate to apply.

```python
query = source.filter(F.col("occurred_minute") < 10).select("site", "wait_minutes")
```

At this point, `query` denotes the requested result. There are three relevant columns to read, even though there are two in the output. The scan needs `occurred_minute` to decide whether to keep each row. It has no reason to read `event_id` for this query. Spark can route a supported filter toward the storage reader, which is called **predicate pushdown**. A Parquet reader can use a suitable file's statistics to skip groups whose contents cannot match. See [9.3.3 CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3).

## 9.4.2.2 Compare the plan with the action

A **logical plan** describes operations on the requested data. A **physical plan** selects how to carry those operations out, such as a particular reader and filter. `query.explain(mode="formatted")` displays the physical outline and details. The fixture plan listed a pushed `LessThan(occurred_minute,10)` filter and a scan schema containing site, minute, and wait. Spark can retain a filter above the reader for row-level correctness. The pushed filter in the plan records the requested optimization. Quantifying its savings would require observing which data was actually read.

The lab marks the query with a job group after the Parquet source has been opened. A **job group** labels jobs started by actions in that part of the application. The status tracker reports no jobs in this group after defining the filter and projection and printing the plan. Calling `query.collect()` then returns four result rows and registers a job in the group. The result contains A's waits 2 and 6 and B's wait 12 and missing. The row for `e9` is excluded.

Run [inspect_lazy_dispatch_query.py](code/9.4.2/inspect_lazy_dispatch_query.py) with `python code/9.4.2/inspect_lazy_dispatch_query.py` using the [9.4 setup](code/README.md#run-9-4). The test used Python 3.13.11, PySpark 4.1.1, and OpenJDK 21 with a temporary Parquet directory. The observed job IDs refer to the marked query only. Opening a real data source can involve listing files or inferring a schema before that query, and an invalid reference can raise during plan analysis. Lazy evaluation postpones these data transformations. For diagnosis, observe source setup and query execution separately.

## 9.4.2.3 Reuse results when the work is worth keeping

Suppose Acme wants both a count for the selected window and an export of its permitted detail. The count and the write are separate actions. Without a reusable materialized result, Spark can execute the underlying transformations again. `cache()` marks a DataFrame for reuse, and computation normally fills the cache as an action needs its partitions. Cache a repeatedly used result when the avoided work is worth holding that data in memory or other configured storage. A one-off filter may be cheaper to read and apply once, and collecting detail still needs an adequately sized driver.

## 9.4.2.4 Try it yourself

Change the query to return only `site` and keep the time filter. Which column can now disappear from the scan, and which one must still be available to evaluate the filter?

<details>
<summary>Worked answer</summary>

The query no longer needs `wait_minutes`, so the supported reader can omit it. The time predicate still needs `occurred_minute`, even though that column does not appear in the collected rows. If storage metadata proves entire files or groups fall outside the interval, the reader may skip them. It still needs the predicate for any remaining rows whose membership cannot be decided from metadata alone.

</details>

Filtering and selecting can follow the existing partitions. The moment Acme asks for one total for each site, its plan has to bring related work together. [9.4.3 Shuffle](QA-9.4.3-shuffle.md#topic-9-4-3)

## 9.4.2.5 Complete runnable example

```python file=inspect_lazy_dispatch_query.py
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import SparkSession, functions as F


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme lazy dispatch query")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    ) as spark, TemporaryDirectory() as folder:
        fixture = spark.createDataFrame(
            [("e1", "A", 2, 2), ("e2", "B", 4, 12), ("e3", "A", 7, 6),
             ("e8", "B", 9, None), ("e9", "A", 10, 4)],
            "event_id string, site string, occurred_minute int, wait_minutes int",
        )
        path = str(Path(folder) / "dispatches")
        fixture.write.parquet(path)
        source = spark.read.parquet(path)

        group = "first-window-query"
        context = spark.sparkContext
        context.setJobGroup(group, "Acme first-window query")
        status = context.statusTracker()
        query = source.filter(F.col("occurred_minute") < 10).select("site", "wait_minutes")
        explanation = StringIO()
        with redirect_stdout(explanation):
            query.explain(mode="formatted")

        before = status.getJobIdsForGroup(group)
        rows = query.collect()
        after = status.getJobIdsForGroup(group)
        assert before == [] and after
        expected = Counter({("A", 2): 1, ("A", 6): 1, ("B", 12): 1, ("B", None): 1})
        assert Counter((row.site, row.wait_minutes) for row in rows) == expected
        assert "LessThan(occurred_minute,10)" in explanation.getvalue()
        read_schema = next(
            line for line in explanation.getvalue().splitlines() if "ReadSchema:" in line
        )
        assert "event_id" not in read_schema and "occurred_minute" in read_schema
        print("Jobs in group before and after collect:", before, sorted(after))
        print(read_schema)
        print("Result rows:", len(rows))


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Spark 4.1.1 RDD Programming Guide, Basics](https://spark.apache.org/docs/4.1.1/rdd-programming-guide.html#basics). Explains transformations, actions, recomputation, and caching.
- [PySpark 4.1.1 DataFrame.explain](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.explain.html). Documents the supported logical and physical plan displays.
- [Apache Spark 4.1.1 Parquet Files](https://spark.apache.org/docs/4.1.1/sql-data-sources-parquet.html#configuration). Describes configurable Parquet filter pushdown.

Verified on: 2026-12-30
