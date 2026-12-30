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
