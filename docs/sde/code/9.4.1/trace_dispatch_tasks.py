import os

from pyspark import TaskContext
from pyspark.sql import SparkSession


def inspect_partition(events):
    context = TaskContext.get()
    event_ids = tuple(event_id for event_id, _site in events)
    yield context.partitionId(), os.getpid(), event_ids


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme task boundaries")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    ) as spark:
        driver_pid = os.getpid()
        events = [("e1", "A"), ("e2", "B"), ("e3", "A"), ("e8", "B")]
        partitions = spark.sparkContext.parallelize(events, 2)
        reports = sorted(partitions.mapPartitions(inspect_partition).collect())

        assert [(part, ids) for part, _, ids in reports] == [
            (0, ("e1", "e2")),
            (1, ("e3", "e8")),
        ]
        assert all(pid != driver_pid for _, pid, _ in reports)
        print("Driver Python process:", driver_pid)
        for partition, pid, event_ids in reports:
            print("Partition", partition, "| Python worker", pid, "| events", event_ids)


if __name__ == "__main__":
    main()
