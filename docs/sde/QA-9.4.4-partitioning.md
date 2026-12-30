<a id="topic-9-4-4"></a>
# 9.4.4 Partitioning

Acme's sample has six rows for Site A and two for Site B. Four tasks initially get two rows each. That layout is balanced for reading, but A's rows are scattered. An engineer repartitions by site to bring the matching records together. Spark still reports four partitions. Two of them now hold all the rows, including one with six. What, exactly, did the engineer ask Spark to balance?

## 9.4.4.1 Separate the count of partitions from the data in them

A **compute partition** is a group of rows handled as one unit of work in a Spark stage. The way Spark divides those rows is the **partitioning**. A partition count describes how many such work units exist. A partitioning key provides a rule for placing particular rows together.

The lab creates eight rows with IDs 0 through 7. IDs below 6 belong to A, and the other two belong to B. Spark's `range` divides the sequence into four input partitions, with two IDs in each. The initial layout gives three partitions of A rows and one of B rows. A simple calculation that visits each row gets four equal-sized pieces. For an operation that requires all A rows together, the three input partitions cannot each independently produce the final keyed result.

```python
by_site = dispatches.repartition(4, "site")
fewer = dispatches.coalesce(2)
```

The two lines start independently from `dispatches`. `repartition(4, "site")` uses hash partitioning, the routing mechanism in [9.4.3 Shuffle](QA-9.4.3-shuffle.md#topic-9-4-3). Every A row goes to one destination, and every B row goes to one destination. The hash chooses from four destinations. Two distinct keys may even collide at one destination, and the remaining partitions can be empty. `coalesce(2)` reduces the number of partitions by grouping existing ones. It does not add a shuffle to redistribute individual rows, so it can preserve unevenness.

## 9.4.4.2 Inspect what tasks actually received

A task that counts its local rows gives the driver a compact report. The lab uses `mapPartitionsWithIndex` on the DataFrame's RDD view. Unlike `mapPartitions`, this call also supplies the partition index.

```python
def describe_partition(index, rows):
    yield index, dict(Counter(row.site for row in rows))
```

For partition 0 of the original layout, `Counter` sees two A rows and emits `{"A": 2}`. An empty partition emits `{}`, so the results include empty work units. The driver never needs the individual rows to compare the layouts.

| Layout | Partition 0 | Partition 1 | Partition 2 | Partition 3 |
| --- | --- | --- | --- | --- |
| Original | A 2 | A 2 | A 2 | B 2 |
| Repartition by site | Empty | B 2 | A 6 | Empty |
| Coalesce | A 4 | A 2, B 2 | | |

Run [compare_dispatch_partitions.py](code/9.4.4/compare_dispatch_partitions.py) with `python code/9.4.4/compare_dispatch_partitions.py` using the [9.4 setup](code/README.md#run-9-4). The values above were observed with PySpark 4.1.1 and adaptive execution disabled. The checks require the correct counts and key co-location. Numeric partition assignments and the grouping chosen by coalescing can depend on the data and execution environment.

Choose the operation by the next task. Coalescing after a large filter can avoid scheduling many tiny pieces. Using it too early can cause fewer tasks to do work that previously ran in parallel. A repartition without a key can redistribute rows to give more even pieces for a downstream operation that has no key-locality requirement. If the next step groups by site, Spark can still need a keyed exchange. Select an appropriate partition size by observing task counts, bytes, and durations, since too many tiny partitions incur scheduling costs and too few limit concurrency.

## 9.4.4.3 Follow the partition name when data reaches storage

Acme can also store files in a directory such as `dispatch_day=2026-12-28/`. A **storage partition** is a grouping in the persisted layout, here by date. A query on that date can allow Spark to skip other directories. A directory can contain many files, and Spark can read file regions or combine small files into a compute partition. Likewise, several writing tasks can write files under the same date.

Another common boundary is a **Parquet row group**, a division inside one file introduced in [9.3.3](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3). Directory selection, file-level and row-group reading, and task partitioning can each reduce different work. When someone asks how many partitions Acme has, ask whether they are counting date directories, input task partitions, or partitions after a particular shuffle.

## 9.4.4.4 Try it yourself

Take the observed by-site layout. If Acme increases the requested number of compute partitions from 4 to 40 while keeping `site` as its only partitioning key, can it give the six A rows to six different tasks at that exchange?

<details>
<summary>Worked answer</summary>

All six A rows have the same key, so the same partition function still chooses one destination for them. The numeric destination can change, and the extra partitions may stay empty. Splitting a hot key requires a different distribution rule and, for a per-site report, a later step that combines its partial results.

</details>

Acme needed matching records together for an aggregation. Its next join can choose between moving the dispatch records by key and distributing the short alias list to the tasks. [9.4.5 Broadcast joins](QA-9.4.5-broadcast-joins.md#topic-9-4-5)

## 9.4.4.5 Complete runnable example

```python file=compare_dispatch_partitions.py
from collections import Counter

from pyspark.sql import SparkSession, functions as F


def describe_partition(index, rows):
    yield index, dict(Counter(row.site for row in rows))


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme compute partitions")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.adaptive.enabled", "false")
        .getOrCreate()
    ) as spark:
        dispatches = spark.range(8, numPartitions=4).select(
            "id", F.when(F.col("id") < 6, "A").otherwise("B").alias("site")
        )
        by_site = dispatches.repartition(4, "site")
        fewer = dispatches.coalesce(2)

        for label, frame, count in (
            ("Original", dispatches, 4),
            ("Repartition by site", by_site, 4),
            ("Coalesce", fewer, 2),
        ):
            layout = sorted(frame.rdd.mapPartitionsWithIndex(describe_partition).collect())
            assert len(layout) == count
            assert sum(group.get("A", 0) for _, group in layout) == 6
            assert sum(group.get("B", 0) for _, group in layout) == 2
            if label == "Repartition by site":
                assert sum("A" in group for _, group in layout) == 1
                assert sum("B" in group for _, group in layout) == 1
            print(label, layout)


if __name__ == "__main__":
    main()
```

## Sources

- [PySpark 4.1.1 DataFrame.repartition](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.repartition.html). Documents keyed hash partitioning and the partition-count argument.
- [PySpark 4.1.1 DataFrame.coalesce](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.coalesce.html). Explains the narrow dependency when reducing partitions and the parallelism trade-off.
- [Apache Spark 4.1.1 Parquet Files, Partition Discovery](https://spark.apache.org/docs/4.1.1/sql-data-sources-parquet.html#partition-discovery). Shows how directory keys become partition columns.
- [Apache Spark 4.1.1 SQL Performance Tuning, Tuning Partitions](https://spark.apache.org/docs/4.1.1/sql-performance-tuning.html#tuning-partitions). Describes grouping files into read partitions and choosing partition counts.

Verified on: 2026-12-30
