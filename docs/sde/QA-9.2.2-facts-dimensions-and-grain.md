<a id="topic-9-2-2"></a>
# 9.2.2 Facts, dimensions, and grain

Acme adds a handling tag to its dispatch report. Now the fleet total says four dispatches, although the validated event table still contains `e1`, `e2`, and `e3`. On a second dashboard, a developer averages the site averages and reports eight minutes of waiting per dispatch. To explain both results, follow what each row represents from its input table to its final aggregate.

## 9.2.2.1 Say in words what one row measures

The **grain** of Acme's detail table is one row per completed dispatch event, identified by `event_id`. A parcel can be returned and dispatched again, so its parcel ID alone would identify too much. The scanner can retry a delivery without another departure, so one row per delivery would identify too little. The dispatch event is the unit that matches this report. It is also the **atomic grain**, the lowest level of detail captured for this process in this model.

**Facts** are observations or measurements at that grain. Acme can count each dispatch and measure its wait in minutes between parcel readiness and dispatch. The **dimensions** are descriptive context, such as the site or dispatch date, that readers use to group or filter those measurements. A site ID gives the event a single site description through the join from [9.2.1 Star vs snowflake schemas](QA-9.2.1-star-vs-snowflake-schemas.md#topic-9-2-1). The count can come from `COUNT(*)` over the fact rows, with no stored constant column.

| Event | Parcel | Site | Wait minutes | Handling tags |
| --- | --- | --- | ---: | --- |
| `e1` | P17 | A | 2 | Fragile, Priority |
| `e2` | P18 | B | 12 | Priority |
| `e3` | P19 | A | 6 | None |

With the original dispatch grain intact, Acme can produce counts and total waiting time per site.

```sql
SELECT site_id, COUNT(*) AS dispatches, SUM(wait_minutes) AS total_wait
FROM dispatch
GROUP BY site_id
ORDER BY site_id
```

The A group has two events and 8 wait minutes. B has one event and 12 wait minutes. A dispatch count is **additive** across disjoint groups of dispatch events. Summing counts yields 3, and summing wait minutes yields 20. An average is **non-additive**. Averaging the site averages, 4 and 12, weights each site equally and answers “what is the average of the site averages?” To answer “how long did the average dispatch wait?”, use the numerator and denominator `(8 + 12) / (2 + 1)`, about 6.67 minutes. Where waits can be missing, an average over observed waits needs the count of observed waits, not the count of all dispatches. An empty denominator needs an explicit result such as unknown.

## 9.2.2.2 Follow the tag join one row at a time

A **bridge table** records associations, here one row for each event and tag pair. Its key `(event_id, tag)` prevents duplicate copies of the same association while allowing an event to have two different tags. For a left join from dispatch to tags, `e1` creates two rows, `e2` creates one, and `e3` creates one row with a missing tag. The resulting count is four and the sum of the waits rises to 22. A join with more than one match has caused **fanout**, the multiplication of input rows into several output rows.

The right fix depends on the question. For “how many priority dispatches and how much did they wait?”, start with dispatches and test membership. The following excerpt uses a subquery, a query inside another query. `EXISTS` tests whether the subquery found any row.

```sql
SELECT COUNT(*), SUM(d.wait_minutes)
FROM dispatch AS d
WHERE EXISTS (
    SELECT 1
    FROM dispatch_tag AS t
    WHERE t.event_id = d.event_id AND t.tag = 'priority'
)
```

On `e1`, the inner query looks for a link with that event ID and tag. It finds Priority, so the outer query keeps the single original row. The same happens for `e2`. For `e3` it finds nothing and the outer query drops the event. The result is 2 priority dispatches and 14 wait minutes.

A per-tag breakdown can legitimately report 2 for Priority and 1 for Fragile, with `e1` contributing to both. Such groups overlap and cannot be summed into a fleet total. To count distinct dispatches for the combined set of tags, filter by existence or count distinct event IDs. Using `SUM(DISTINCT wait_minutes)` deduplicates measured values, so it would also collapse two different events that both waited six minutes. For a report that must divide a total among overlapping tags, Acme needs an explicit rule for allocating each event's contribution.

## 9.2.2.3 Keep observations of a backlog at their own grain

The shift lead also wants to see how many parcels remain pending. That number is measured for a site at a scheduled time. This is a **periodic snapshot fact table**, with one row per site per observation time. Acme's site readings are taken at the same instant for each snapshot, and a parcel belongs to a single site's backlog at that instant.

| Observation time | A pending | B pending | Fleet pending |
| --- | ---: | ---: | ---: |
| 09:00 | 8 | 4 | 12 |
| 09:10 | 5 | 3 | 8 |

The fleet had 8 pending at 09:10. Adding both time rows yields 20, which repeatedly counts any parcel present in both snapshots. Pending count is **semi-additive** in this model. It can be added across sites for the same instant. Across time, a question such as end-of-window backlog needs a particular observation. A question about the average backlog over a shift needs a separately defined time aggregation and a policy for missing observations.

A join of the two detail tables on site would pair each dispatch with both snapshots for that site. Instead, aggregate dispatches to one row per site for the interval, then choose the 09:10 snapshot so the backlog also has at most one row per site. Use a shared site dimension as the report's row list. A **conformed dimension** provides consistent descriptions and grouping values across business processes, so the outputs can be aligned by site. Acme can reuse the same site definition for dispatches and backlog.

```sql
WITH sent AS (
    SELECT site_id, COUNT(*) AS dispatches
    FROM dispatch
    GROUP BY site_id
)
SELECT s.site_id, COALESCE(sent.dispatches, 0), b.pending
FROM site AS s
LEFT JOIN sent ON sent.site_id = s.site_id
LEFT JOIN backlog AS b ON b.site_id = s.site_id AND b.observed_minute = 10
ORDER BY s.site_id
```

The `WITH` clause names the intermediate grouped result `sent`. In this complete dispatch fixture, a site missing from `sent` had no events, so `COALESCE` substitutes zero. A missing snapshot is a missing observation. The query preserves `NULL` for its pending count. Keeping the time filter in the join condition preserves the site row even when its observation is missing.

An **accumulating snapshot** serves a third kind of question. If Acme needs each shipment attempt's progress through recorded milestones, it can use one row per attempt and fill in the ready, dispatched, and delivered times as each milestone occurs. The dispatch fact records an event, the backlog snapshot measures a point in time, and the accumulating snapshot tracks an instance of a process. They can share site or date dimensions while retaining their own row meanings.

## 9.2.2.4 Verify the counts and try a variation

Run [check_dispatch_grain.py](code/9.2.2/check_dispatch_grain.py) with `python code/9.2.2/check_dispatch_grain.py`. It was tested with Python 3.13.11 and SQLite 3.45.1. It uses the three validated dispatches for just this interval, so `dispatch` contains no records from other windows. A deployed dispatch report would filter the event timestamps before grouping. The lab checks the join fanout, the dispatch-weighted mean, the priority counts, the snapshot totals, and that deleting B's 09:10 observation leaves its published backlog unknown.

Suppose the lead now requests a total for all dispatches tagged Priority **or** Fragile. Which result should the report show for count and wait? What happens if you sum the results for the two tags?

<details>
<summary>Worked answer</summary>

Use the same `EXISTS` filter with `t.tag IN ('priority', 'fragile')`. Both tags match `e1`, but the condition keeps its fact row once. `e2` matches Priority, and `e3` matches neither. The correct result for the union is 2 events and 14 wait minutes. Adding the tag-level results gives 3 and 16 because `e1` contributes one extra dispatch and two extra minutes.

</details>

Once the grain and grouping are explicit, the remaining question is which description an old event should carry when a site changes region. [9.2.3 Slowly changing dimensions](QA-9.2.3-slowly-changing-dimensions-scd-types.md#topic-9-2-3)

## 9.2.2.5 Complete runnable example

```python file=check_dispatch_grain.py
import math
import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE site (site_id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL);
    CREATE TABLE dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES site(site_id),
        wait_minutes INTEGER NOT NULL CHECK (wait_minutes >= 0)
    );
    CREATE TABLE dispatch_tag (
        event_id TEXT NOT NULL REFERENCES dispatch(event_id),
        tag TEXT NOT NULL,
        PRIMARY KEY (event_id, tag)
    );
    CREATE TABLE backlog (
        site_id TEXT NOT NULL REFERENCES site(site_id),
        observed_minute INTEGER NOT NULL,
        pending INTEGER NOT NULL CHECK (pending >= 0),
        PRIMARY KEY (site_id, observed_minute)
    );

    INSERT INTO site VALUES ('A', 'Harbor'), ('B', 'Hill');
    INSERT INTO dispatch VALUES ('e1', 'A', 2), ('e2', 'B', 12), ('e3', 'A', 6);
    INSERT INTO dispatch_tag VALUES ('e1', 'fragile'), ('e1', 'priority'), ('e2', 'priority');
    INSERT INTO backlog VALUES ('A', 0, 8), ('A', 10, 5), ('B', 0, 4), ('B', 10, 3);
"""

DISPATCH_SUMMARY = """
    SELECT site_id, COUNT(*) AS dispatches, SUM(wait_minutes) AS total_wait
    FROM dispatch
    GROUP BY site_id
    ORDER BY site_id
"""

PRIORITY_SUMMARY = """
    SELECT COUNT(*), SUM(d.wait_minutes)
    FROM dispatch AS d
    WHERE EXISTS (
        SELECT 1
        FROM dispatch_tag AS t
        WHERE t.event_id = d.event_id AND t.tag = 'priority'
    )
"""

SITE_REPORT = """
    WITH sent AS (
        SELECT site_id, COUNT(*) AS dispatches
        FROM dispatch
        GROUP BY site_id
    )
    SELECT s.site_id, COALESCE(sent.dispatches, 0), b.pending
    FROM site AS s
    LEFT JOIN sent ON sent.site_id = s.site_id
    LEFT JOIN backlog AS b ON b.site_id = s.site_id AND b.observed_minute = 10
    ORDER BY s.site_id
"""


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        site_stats = db.execute(DISPATCH_SUMMARY).fetchall()
        assert site_stats == [("A", 2, 8), ("B", 1, 12)]
        average = sum(total for _, _, total in site_stats) / sum(
            count for _, count, _ in site_stats
        )
        assert math.isclose(average, 20 / 3)
        print("Site counts and minutes:", site_stats, "| fleet average:", round(average, 2))

        multiplied = db.execute("""
            SELECT COUNT(*), SUM(d.wait_minutes)
            FROM dispatch AS d
            LEFT JOIN dispatch_tag AS t ON t.event_id = d.event_id
        """).fetchone()
        priority = db.execute(PRIORITY_SUMMARY).fetchone()
        assert multiplied == (4, 22)
        assert priority == (2, 14)
        print("After joining tags:", multiplied, "| priority events only:", priority)

        snapshots = db.execute("""
            SELECT observed_minute, SUM(pending)
            FROM backlog
            GROUP BY observed_minute
            ORDER BY observed_minute
        """).fetchall()
        report = db.execute(SITE_REPORT).fetchall()
        assert snapshots == [(0, 12), (10, 8)]
        assert report == [("A", 2, 5), ("B", 1, 3)]
        print("Backlog at each observed minute:", snapshots)
        print("Dispatches by site with 09:10 backlog:", report)

        with db:
            db.execute("DELETE FROM backlog WHERE site_id = 'B' AND observed_minute = 10")
        assert db.execute(SITE_REPORT).fetchall() == [("A", 2, 5), ("B", 1, None)]
        print("Missing B observation stays unknown")


if __name__ == "__main__":
    main()
```

## Sources

- [Kimball Group, Grain](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/). Establishes grain as the contract for a fact row and distinguishes detailed and summarized grains.
- [Kimball Group, Additive, Semi-Additive, and Non-Additive Facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/). Describes when components can be aggregated before calculating a ratio.
- [Kimball Group, Potential Bridge Table Detours](https://www.kimballgroup.com/2014/05/design-tip-166-potential-bridge-table-detours/). Explains how a multivalued association leads to over-counting and when allocation can help.
- [Kimball Group, Dimensional Modeling Techniques](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/). Indexes the three main fact table grains, conformed dimensions, and the multipass approach to combining fact tables.

Verified on: 2026-12-29
