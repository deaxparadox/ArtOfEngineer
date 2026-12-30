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
