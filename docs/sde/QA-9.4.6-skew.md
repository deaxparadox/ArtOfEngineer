<a id="topic-9-4-6"></a>
# 9.4.6 Skew

On most mornings Acme's site report progresses steadily. On the first day of a major dispatch campaign, almost all tasks complete while one keeps running. Site A handled 90 percent of the events that day. The pipeline was partitioned by site, so that last task inherited most of the records even though the cluster had idle capacity.

## 9.4.6.1 Locate the uneven work

**Data skew** is an uneven distribution of data or work across partitions. A long-running task that holds up the next stage is a **straggler**. A single large key is one cause. Unequal file sizes, many matching rows in a join, and records that cost more to process can produce similar symptoms. To distinguish them, Acme compares late tasks with typical tasks in the same stage. A task with far more shuffle input or output rows points toward uneven data. A task with similar rows and bytes but much more time can point toward a different bottleneck.

For the lab, Acme generates 10,000 distinct dispatch records with numeric IDs. The first 9,000 belong to A and the remaining 1,000 to B. Wait minutes are generated as each ID's remainder modulo 19 so the values vary. `repartition(16, "site")` explicitly redistributes the records by site, using [9.4.4 Partitioning](QA-9.4.4-partitioning.md#topic-9-4-4). In the observed local run, the nonempty partitions had 1,000 and 9,000 rows. The other fourteen had none. Requests for more partitions would still send every A row to one destination if the site remained the only partitioning key.

An ordinary `groupBy("site")` with sums can be cheaper than exchanging all those raw rows. As [9.4.3 Shuffle](QA-9.4.3-shuffle.md#topic-9-4-3) shows, Spark can combine counts and sums before the exchange. The lab deliberately measures layouts that redistribute whole dispatch records to expose the effect of a hot key. In a real report, inspect the actual stage before adding another transformation.

## 9.4.6.2 Give the busy site several temporary keys

If work must move at record grain, Acme can add a **salt**, a temporary field that splits a frequent key into several subgroups. For every A dispatch, take its numeric ID modulo 4. IDs 0, 1, 2, and 3 give salts 0 through 3, and ID 4 returns to salt 0. Keep B's salt at 0 since it is already small. `F.lit(4)` makes 4 a Spark column expression holding a constant, and `F.pmod` returns the positive-modulo result for this divisor.

```python
salted = dispatches.withColumn(
    "salt",
    F.when(F.col("site") == "A", F.pmod("id", F.lit(4))).otherwise(0),
)
salted_layout = salted.repartition(16, "site", "salt")
```

The new routing key is the pair. `("A", 0)` and `("A", 1)` can go to different tasks. Each salt owns 2,250 A rows in the synthetic data, and the measured layout placed those four groups in four separate partitions. B occupied another partition of 1,000 rows. The largest measured partition decreased from 9,000 to 2,250 rows. Different keys can still hash to the same partition, and a real choice of ID or salt function may yield an uneven split.

The salt is temporary because the dashboard still wants one row per site. Group first by `site` and `salt` to produce a dispatch count and wait sum for each subgroup. Then combine those partial counts and sums by site. The second grouping adds one stage of aggregation work and preserves the report's original meaning. For an average with missing waits, keep the observed-wait count with the total and divide only at the end. Some aggregations, such as an exact median, cannot be rebuilt from the medians of the subgroups alone.

## 9.4.6.3 Check the result and the cost separately

Run [split_hot_site.py](code/9.4.6/split_hot_site.py) with `python code/9.4.6/split_hot_site.py` using the [9.4 setup](code/README.md#run-9-4). The PySpark 4.1.1 run compared raw-row routing with the same 16 partition slots. It also executed both the ordinary aggregate and the salted aggregate. Both returned A with 9,000 dispatches and 80,961 wait minutes, and B with 1,000 dispatches and 9,000 minutes. Matching the sums checks correctness. The measured partition sizes describe where the raw rows landed. Comparing the elapsed time of the aggregate plans would require timing those actions on representative data.

For joins, the correction can differ. A [broadcast join](QA-9.4.5-broadcast-joins.md#topic-9-4-5) can remove the need to shuffle facts by a hot key when the other side is small. For a shuffled join with two large inputs, Spark's AQE can split eligible skewed sort-merge join partitions and replicate the needed data from the other side. If Acme salts a join manually, it must arrange for every split of the fact key to find its matching reference data. Giving unrelated salts to the two inputs can lose valid matches.

## 9.4.6.4 Try it yourself

Acme replaces the dispatch's numeric ID with a site-local sequence number that advances by four for every event. It keeps taking the ID modulo 4. What happens to the busiest site's salt distribution? How would you check a replacement?

<details>
<summary>Worked answer</summary>

Every ID in that sequence has the same remainder modulo 4. All of A's rows get the same salt and remain together at the exchange. Use an expression that actually varies across dispatches in that key, such as a suitable hash of a stable per-event identifier. Measure the counts by salt and after the hash exchange, since several salt values can still share a destination. Check that combining the subtotals returns the same report as the ordinary aggregation.

</details>

Even a well-balanced read stage can spend much of its time opening files. Acme's last Spark problem comes from the way many small ingestion runs accumulate on disk. [9.4.7 Small files](QA-9.4.7-small-files.md#topic-9-4-7)

## 9.4.6.5 Complete runnable example

```python file=split_hot_site.py
from pyspark.sql import SparkSession, functions as F


def count_partition(rows):
    yield sum(1 for _ in rows)


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme hot site")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.adaptive.enabled", "false")
        .config("spark.sql.shuffle.partitions", "16")
        .getOrCreate()
    ) as spark:
        dispatches = spark.range(10_000, numPartitions=4).select(
            "id",
            F.when(F.col("id") < 9_000, "A").otherwise("B").alias("site"),
            (F.col("id") % 19).alias("wait_minutes"),
        )
        salted = dispatches.withColumn(
            "salt",
            F.when(F.col("site") == "A", F.pmod("id", F.lit(4))).otherwise(0),
        )
        ordinary_layout = dispatches.repartition(16, "site")
        salted_layout = salted.repartition(16, "site", "salt")
        ordinary_sizes = ordinary_layout.rdd.mapPartitions(count_partition).collect()
        salted_sizes = salted_layout.rdd.mapPartitions(count_partition).collect()
        assert sum(ordinary_sizes) == sum(salted_sizes) == 10_000
        assert max(ordinary_sizes) == 9_000 and max(salted_sizes) < 9_000

        ordinary = dispatches.groupBy("site").agg(
            F.count("*").alias("dispatches"), F.sum("wait_minutes").alias("total_wait")
        )
        partial = salted.groupBy("site", "salt").agg(
            F.count("*").alias("dispatches"), F.sum("wait_minutes").alias("total_wait")
        )
        rebuilt = partial.groupBy("site").agg(
            F.sum("dispatches").alias("dispatches"), F.sum("total_wait").alias("total_wait")
        )
        result = sorted(tuple(row) for row in ordinary.collect())
        assert result == sorted(tuple(row) for row in rebuilt.collect())
        assert [(site, count) for site, count, _ in result] == [("A", 9_000), ("B", 1_000)]
        print("Rows in nonempty original partitions:", sorted(filter(None, ordinary_sizes)))
        print("Rows in nonempty salted partitions:", sorted(filter(None, salted_sizes)))
        print("Both aggregation paths:", result)


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Spark 4.1.1 Web UI, Stage detail](https://spark.apache.org/docs/4.1.1/web-ui.html#stage-detail). Documents how to inspect task durations, spills, shuffle reads, and task distributions.
- [Apache Spark 4.1.1 SQL Performance Tuning, Optimizing Skew Join](https://spark.apache.org/docs/4.1.1/sql-performance-tuning.html#optimizing-skew-join). Describes splitting and replication for eligible skewed join partitions.
- [PySpark 4.1.1 functions.pmod](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.functions.pmod.html). Documents the modulo operation used to split the fixture's busy site.

Verified on: 2026-12-30
