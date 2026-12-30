<a id="topic-9-4-5"></a>
# 9.4.5 Broadcast joins

The monthly dispatch rows carry device codes such as A01 and B01. The reference table that translates those codes to site IDs is short. Acme's first Spark plan shuffles both inputs so matching codes meet. Most of the movement is the dispatch archive. Would it be cheaper to send the short lookup table to the workers that already have the dispatches?

## 9.4.5.1 Compare two ways of finding the same match

Start with the [pandas site mapping from 9.3.1](QA-9.3.1-pandas.md#topic-9-3-1). The left input has five dispatch records. The right input maps A01 to A and B01 to B. `e4` carries X99, which has no mapping. Both plans use a left join so `e4` survives with a missing site, allowing Acme to account for it.

```python
shuffled = dispatches.join(sites, on="code", how="left")
broadcasted = dispatches.join(F.broadcast(sites), on="code", how="left")
```

The first plan in this experiment uses a **sort-merge join**. It shuffles both sides by code to get matching keys into corresponding partitions, sorts each side by that key, then walks the sorted groups together. When a task reaches A01 on the dispatch side, the matching A01 row is in the corresponding reference partition. A large dispatch table can make its side of the shuffle expensive.

A **broadcast join** distributes a copy of one join side for the tasks that process the other side. For this equality condition, Spark chooses a **broadcast hash join**. Spark prepares a hash table on the reference side and distributes it through a `BroadcastExchange`. The side that supplies this table is the **build side**. Each task reads its partition of the dispatches and probes the table with each code. The partition containing `e1` can look up A01 locally and return A, and the partition containing X99 returns a missing match. The input layout of the dispatches can be retained for this join.

```text
          small site mapping -> broadcast hash lookup
                                      |
                                      v
dispatch partition -> match rows by code -> joined rows
```

This strategy changes placement and communication. With the same distinct lookup keys, it returns the same matches. If the source has two rows for A01, both joins can duplicate dispatches for A01. Enforce the mapping's key contract independently of the chosen physical plan.

## 9.4.5.2 Verify which exchange Spark chose

Run [compare_site_join_plans.py](code/9.4.5/compare_site_join_plans.py) with `python code/9.4.5/compare_site_join_plans.py` using the [9.4 setup](code/README.md#run-9-4). The PySpark 4.1.1 lab disables automatic broadcast and adaptive execution to make the comparison reproducible. The unhinted plan produced `SortMergeJoin` with two hash exchanges. The marked plan produced `BroadcastHashJoin` with `BuildRight` and one broadcast exchange, with no hash exchange on the dispatch input. Both actions returned A for `e1` and `e3`, B for `e2` and `e8`, and a missing site for `e4`.

Spark can often choose a broadcast on its own using its estimate of the build side's size and the configured threshold. `F.broadcast` supplies an explicit strategy hint. Spark gives broadcast hints priority when they are applicable, but the join type and supported strategy still govern the final plan. AQE can also revise some initial join choices using runtime statistics. Inspect the physical plan and the observed query for the actual decision.

## 9.4.5.3 Count the copies before choosing a side

Broadcast saves fact-side movement when the lookup is truly small. The dataset still has to be prepared and distributed, and the lookup has to fit alongside the rest of the working data. For a rough illustration, a 25 MiB in-memory lookup held in each of eight executor processes consumes about 200 MiB across those processes, before other costs. That estimate requires the *in-memory* representation, which can differ from the size of a compressed file on disk. Building or waiting for an unexpectedly large broadcast can consume memory or hit the broadcast timeout.

Acme can project the reference to the actual key and attributes and filter it to the relevant slice if that preserves the required matches. A large site history with several versions per site may need a different join design, including the version boundaries from [9.2.3](QA-9.2.3-slowly-changing-dimensions-scd-types.md#topic-9-2-3). The tiny local comparison verifies plan shape and row equality. Whether a broadcast is faster depends on the input sizes, task distribution, and memory in the deployed job.

## 9.4.5.4 Try it yourself

A new alias feed accidentally includes two copies of A01. The two plans now produce seven joined rows instead of five. Should the engineer raise the broadcast threshold to fix the report?

<details>
<summary>Worked answer</summary>

Both A01 dispatches match two reference rows, so each gains one extra joined row. The threshold changes how Spark finds matches and has no effect on their meaning. Validate that each alias resolves to one intended reference row. Identical retries can be resolved by an explicit deduplication rule, while conflicting claims about a code need investigation before publishing counts.

</details>

Broadcast can avoid one exchange for Acme's alias join. Some operations still have to distribute by key, and a busy site can leave one partition with most of the work. [9.4.6 Skew](QA-9.4.6-skew.md#topic-9-4-6)

## 9.4.5.5 Complete runnable example

```python file=compare_site_join_plans.py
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
```

## Sources

- [Apache Spark 4.1.1 SQL Performance Tuning, Optimizing the Join Strategy](https://spark.apache.org/docs/4.1.1/sql-performance-tuning.html#optimizing-the-join-strategy). Documents automatic broadcast selection, strategy hints, join support, and broadcast timeout.
- [PySpark 4.1.1 functions.broadcast](https://spark.apache.org/docs/4.1.1/api/python/reference/pyspark.sql/api/pyspark.sql.functions.broadcast.html). Documents the marker for the broadcast input.
- [Apache Spark 4.1.1 SQL Join Syntax](https://spark.apache.org/docs/4.1.1/sql-ref-syntax-qry-select-join.html). Defines left-join behavior independent of execution strategy.

Verified on: 2026-12-30
