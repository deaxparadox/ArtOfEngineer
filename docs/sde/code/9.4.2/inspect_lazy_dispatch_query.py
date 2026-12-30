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
