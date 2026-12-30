<a id="topic-9-4-7"></a>
# 9.4.7 Small files

Acme publishes dispatch files every few minutes. A day with few events can still create a long list of files under its date directory. The next morning's report has little data to scan, but it must discover and open all of those files. Acme can rewrite the day's files into a few larger ones without changing which dispatches the report sees.

## 9.4.7.1 Account for the cost of opening files

A Parquet reader inspects file metadata to find the relevant column chunks and row groups. See [9.3.3 CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3). With many small files, the reader pays to discover files, open them, and read their metadata for relatively few data bytes per file. On object storage those operations may involve remote requests. Splitting sources into too many read tasks also increases scheduling overhead, although Spark can pack several small files into one task.

Spark's file reader planning can model a file open with the setting `spark.sql.files.openCostInBytes`, an estimate of how much data could be read in the time it takes to open a file. The setting helps Spark group file reads into partitions. It changes the read plan and leaves the stored files in place. Acme can change the layout itself through **compaction**, a rewrite that combines many small files into fewer larger files while retaining their logical records.

## 9.4.7.2 Rewrite one date and verify the rows

The lab uses 120 synthetic dispatch rows assigned to one date, 2026-12-28. A and B alternate. It first writes the data with 12 compute partitions and calls `write.partitionBy("dispatch_day")` so the files go under the same date directory. This writer option creates the storage grouping from [9.4.4 Partitioning](QA-9.4.4-partitioning.md#topic-9-4-4). It does not force all rows for the date into one file. In this example all 12 writing partitions contribute data to that directory.

```python
source = spark.read.parquet(str(before))
write_day(source.repartition(3), after)
```

The source reader opens the written files. Repartitioning reshuffles the records into three compute partitions for the next write. In the example each one gets enough rows to write a file. Repartitioning asks for three outputs even if the reader has packed the small input files into fewer than three compute partitions. Coalescing could only reduce the existing count. `write_day` uses the same date layout and writes to a separate directory. There is no sort requirement here. The check compares the complete logical rows before and after, including the recovered date column. The equality check sorts the 120 rows in the driver for convenience. At production scale, check key coverage and duplicates with distributed queries instead of collecting the archive.

Run [compact_dispatch_files.py](code/9.4.7/compact_dispatch_files.py) with `python code/9.4.7/compact_dispatch_files.py` using the [9.4 setup](code/README.md#run-9-4). The PySpark 4.1.1 local run created 12 Parquet data files before the rewrite and 3 after it. All 120 rows matched. One run measured 9,241 bytes before compaction and 2,726 after, counting the Parquet data files only. Fixed metadata takes up a larger share of tiny files, and encoding effects are specific to these files. Scan latency and object-store request counts would need a separate measurement on the target storage.

```text
One date from the source -> read 12 data files
                         -> redistribute to 3 tasks
                         -> write 3 data files for that date
                         -> check logical rows match
```

## 9.4.7.3 Publish the rewrite as one committed version

The lab stops after validation. Both file sets exist in temporary directories until the script exits. For a real report, Acme needs a single committed set of files. If a reader lists one directory while new files are written and old ones are deleted, it can encounter both file sets or a gap. In a managed table such as Iceberg, a compaction action can replace the file set in a new snapshot. Readers use the snapshot they opened, as described in [9.1.5 Lake, warehouse, and lakehouse](QA-9.1.5-lake-warehouse-and-lakehouse.md#topic-9-1-5). For plain files, Acme could write to a new versioned location and publish a pointer through metadata with an appropriate commit mechanism. Old files can remain available until retention and active readers permit deletion.

There is a cost to this rewrite. It uses read bandwidth, shuffle work for the chosen repartition, and write bandwidth. A small number of very large files can also reduce available parallelism for some queries and can make small corrections more expensive. Avoid high-cardinality storage keys, such as event IDs, if they create a directory for every record. Choose a target using the actual file size distribution, update cadence, and repeated read workload. Compacting busy date partitions after several ingestion runs can amortize the rewrite.

## 9.4.7.4 Try it yourself

Acme changes the writer to `source.coalesce(1).write.partitionBy("dispatch_day")` and runs it over a month. Will it always create one monthly file? What could the change do to the job's throughput?

<details>
<summary>Worked answer</summary>

One compute partition gives one active writer task for the reduced data at that step. That task can still write distinct files for distinct date directories, and a writer can roll additional files according to its settings. It also concentrates a month's output on a single task, which can slow the write and constrain parallelism upstream. Keep the desired date layout and make the file-count decision for a realistic amount of data, with enough task parallelism for the workload.

</details>

Spark can divide a computation many ways even when the logical dispatch records stay the same. A useful layout lets the next reader do the work it needs without making the writer or the largest task carry the whole job.

## 9.4.7.5 Complete runnable example

```python file=compact_dispatch_files.py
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
```

## Sources

- [Apache Spark 4.1.1 SQL Performance Tuning, Tuning Partitions](https://spark.apache.org/docs/4.1.1/sql-performance-tuning.html#tuning-partitions). Describes file opening estimates and how output partition choices affect the number of files.
- [PySpark 4.1.1 DataFrameWriter.partitionBy](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrameWriter.partitionBy.html). Documents the directory layout created by partition columns.
- [Apache Iceberg Maintenance, Compact data files](https://iceberg.apache.org/docs/latest/maintenance/#compact-data-files). Describes rewriting small data files to reduce metadata and file-open overhead.

Verified on: 2026-12-30
