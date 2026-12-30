<a id="topic-9-4-3"></a>
# 9.4.3 Shuffle

Acme's first worker sees `e1` from A and `e2` from B. The second sees `e3` from A and `e8` from B. Both can compute counts for their own data. If each worker writes its own result as the final count, A and B each appear twice. A correct report needs to combine all contributions for a site before publishing.

## 9.4.3.1 Work as far as you can on each partition

A **narrow dependency** allows a task to get its input from a limited set of parent partitions without redistributing records across them. Think of filtering out `e9` in [9.4.2 Lazy evaluation](QA-9.4.2-lazy-evaluation.md#topic-9-4-2). A task reading partition 0 can decide whether each row in that partition belongs in the report on its own. A grouped report creates a different dependency. Either input partition can contribute to A or B, so both may have data needed by a given output partition.

A **shuffle** redistributes data between partitions. In this lesson Spark assigns the site key to an output partition using a hash, a function that turns the key into a number used for choosing a destination. Every contribution for A can then meet in the same output partition. Different sites can share the same destination without merging into one group. The grouping expression still compares site values.

Acme keeps both dispatch count and observed wait count, since `e8` has a missing wait. This is the grouping from [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1) expressed in Spark.

```python
report = dispatches.groupBy("site").agg(
    F.count("*").alias("dispatches"),
    F.count("wait_minutes").alias("observed_waits"),
    F.sum("wait_minutes").alias("total_wait"),
)
```

The aggregation can combine values before shipping them. For A, the first partition contributes one dispatch, one measurement, and 2 wait minutes. The second contributes one dispatch, one measurement, and 6 minutes. For B, the first contributes one dispatch with a wait of 12. The second contributes one dispatch with zero observed waits and no value to add. After the exchange, A has two dispatches, two measurements, and a sum of 8. B has two dispatches, one measurement, and a sum of 12.

```text
Input p0 -> partial A and B ----+
                                +-> exchange by site
Input p1 -> partial A and B ----+        |
                                         v
                              merge each site's totals
```

## 9.4.3.2 Read the boundary in the execution plan

Run [trace_dispatch_shuffle.py](code/9.4.3/trace_dispatch_shuffle.py) with `python code/9.4.3/trace_dispatch_shuffle.py` using the [9.4 setup](code/README.md#run-9-4). It uses PySpark 4.1.1 in local mode with two shuffle partitions. The lab turns off **Adaptive Query Execution (AQE)**, Spark SQL's ability to revise parts of a plan with runtime statistics. That keeps the fixture's partition count visible.

The physical plan shows `partial_sum` below `Exchange hashpartitioning` and the final aggregate above the exchange. Plans display the parent operator above its inputs, so follow the data from the scan at the bottom to the final result at the top. The example observes one result job with two stages. The upstream tasks prepare the partial results for the exchange. The downstream tasks read the exchanged data and complete the aggregation. This test establishes the plan and results in one JVM. A distributed run can transfer shuffle blocks between machines.

A shuffle costs more than a local filter. Upstream tasks encode and organize their output, downstream tasks fetch the relevant blocks, and Spark may write temporary data to disk. Work that exceeds the available working memory can **spill**, which means temporarily writing some intermediate state to disk. Row sizes and the concentration of keys affect those costs. Filtering early and projecting only needed columns can reduce the data that reaches a shuffle. For other queries, reusing an existing layout that satisfies the next operator's requirements can avoid the exchange entirely.

## 9.4.3.3 Try it yourself

A teammate groups by site and calculates the average wait on each partition. They propose averaging the resulting partition averages. When would that give the correct result, and what should Acme carry across the shuffle instead?

<details>
<summary>Worked answer</summary>

Giving the local averages equal weight is safe if they represent the same number of observations for that site, or if their values happen to make the weighted result identical. A large partition and a small one usually deserve different weights. Carry the total wait and observed-wait count from each partition. Sum both and divide once after combining them. A row with an unknown wait contributes to the dispatch count and has no weight in the wait average.

</details>

Once Acme can recognize an exchange in a plan, it can ask how the data was divided before and after that boundary. [9.4.4 Partitioning](QA-9.4.4-partitioning.md#topic-9-4-4)

## 9.4.3.4 Complete runnable example

```python file=trace_dispatch_shuffle.py
from contextlib import redirect_stdout
from io import StringIO

from pyspark.sql import SparkSession, functions as F


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme dispatch shuffle")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.adaptive.enabled", "false")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    ) as spark:
        context = spark.sparkContext
        source = context.parallelize([("A", 2), ("B", 12), ("A", 6), ("B", None)], 2)
        dispatches = spark.createDataFrame(source, "site string, wait_minutes int")
        report = dispatches.groupBy("site").agg(
            F.count("*").alias("dispatches"),
            F.count("wait_minutes").alias("observed_waits"),
            F.sum("wait_minutes").alias("total_wait"),
        )
        explanation = StringIO()
        with redirect_stdout(explanation):
            report.explain()
        plan = explanation.getvalue()
        assert "Exchange hashpartitioning" in plan and "partial_sum" in plan

        context.setJobGroup("dispatch-shuffle", "Acme site aggregation")
        result = sorted(tuple(row) for row in report.collect())
        assert result == [("A", 2, 2, 8), ("B", 2, 1, 12)]
        status = context.statusTracker()
        stage_counts = [
            len(status.getJobInfo(job).stageIds)
            for job in status.getJobIdsForGroup("dispatch-shuffle")
        ]
        assert 2 in stage_counts
        print(plan)
        print("Stages per observed job:", stage_counts)
        print("Report:", result)


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Spark 4.1.1 RDD Programming Guide, Shuffle operations](https://spark.apache.org/docs/4.1.1/rdd-programming-guide.html#shuffle-operations). Explains redistribution, map and reduce tasks, and shuffle costs.
- [Apache Spark 4.1.1 SQL Performance Tuning](https://spark.apache.org/docs/4.1.1/sql-performance-tuning.html#adaptive-query-execution). Documents runtime adaptation and shuffle partition handling.
- [Apache Spark 4.1.1 NULL Semantics, Aggregate Operator](https://spark.apache.org/docs/4.1.1/sql-ref-null-semantics.html#builtin-aggregate-expressions). Documents the treatment of missing values by `COUNT` and `SUM`.

Verified on: 2026-12-30
