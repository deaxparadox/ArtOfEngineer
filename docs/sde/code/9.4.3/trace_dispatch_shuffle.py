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
