from contextlib import redirect_stdout
from io import StringIO

from pyspark.sql import SparkSession, functions as F


def physical_plan(query):
    explanation = StringIO()
    with redirect_stdout(explanation):
        query.explain()
    return explanation.getvalue()


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme site alias joins")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.adaptive.enabled", "false")
        .config("spark.sql.autoBroadcastJoinThreshold", "-1")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    ) as spark:
        dispatches = spark.createDataFrame(
            [("e1", "A01"), ("e2", "B01"), ("e3", "A01"), ("e4", "X99"), ("e8", "B01")],
            "event_id string, code string",
        )
        sites = spark.createDataFrame([("A01", "A"), ("B01", "B")], "code string, site string")
        shuffled = dispatches.join(sites, on="code", how="left")
        broadcasted = dispatches.join(F.broadcast(sites), on="code", how="left")

        sort_plan = physical_plan(shuffled)
        broadcast_plan = physical_plan(broadcasted)
        assert "SortMergeJoin" in sort_plan
        assert sort_plan.count("Exchange hashpartitioning") == 2
        assert "BroadcastHashJoin" in broadcast_plan and "BuildRight" in broadcast_plan
        assert "Exchange hashpartitioning" not in broadcast_plan

        expected = [("e1", "A"), ("e2", "B"), ("e3", "A"), ("e4", None), ("e8", "B")]
        for query in (shuffled, broadcasted):
            rows = query.select("event_id", "site").collect()
            assert sorted(tuple(row) for row in rows) == expected
        print(sort_plan)
        print(broadcast_plan)
        print("Both joins:", expected)


if __name__ == "__main__":
    main()
