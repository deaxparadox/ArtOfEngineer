from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import SparkSession, functions as F


def write_day(frame, destination):
    frame.write.partitionBy("dispatch_day").parquet(str(destination))


def read_rows(spark, path):
    return sorted(tuple(row) for row in spark.read.parquet(str(path)).collect())


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme Parquet compaction")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.adaptive.enabled", "false")
        .getOrCreate()
    ) as spark, TemporaryDirectory() as workspace:
        before = Path(workspace) / "source"
        after = Path(workspace) / "compacted"
        day = "2026-12-28"
        dispatches = spark.range(120, numPartitions=12).select(
            "id",
            F.when(F.col("id") % 2 == 0, "A").otherwise("B").alias("site"),
            F.lit(day).alias("dispatch_day"),
        )
        write_day(dispatches, before)

        source = spark.read.parquet(str(before))
        write_day(source.repartition(3), after)
        old_files = sorted((before / f"dispatch_day={day}").glob("*.parquet"))
        new_files = sorted((after / f"dispatch_day={day}").glob("*.parquet"))
        old_rows = read_rows(spark, before)
        new_rows = read_rows(spark, after)

        assert len(old_rows) == 120 and old_rows == new_rows
        assert len(old_files) == 12 and len(new_files) == 3
        print("Parquet data files:", len(old_files), "->", len(new_files))
        print("Bytes before and after:", sum(p.stat().st_size for p in old_files),
              sum(p.stat().st_size for p in new_files))
        print("Identical rows:", len(new_rows))


if __name__ == "__main__":
    main()
