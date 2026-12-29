<a id="topic-9-2-1"></a>
# 9.2.1 Star vs snowflake schemas

Acme's shift lead can count dispatches by site. Now regional leads want to group the same dispatches by region and drill down from a total to its sites. An analyst proposes adding the site's name and region to every dispatch row. That makes the first query easy. When the display name “North” changes to “Northern,” however, the dispatches loaded before the rename still say North, and new dispatches say Northern. One region can turn into two bars on the dashboard.

## 9.2.1.1 Put the event and its description at different levels

Start with the three events from [9.1.1 Data lifecycle](QA-9.1.1-data-lifecycle.md#topic-9-1-1). The validated input contains `e1` and `e3` from Site A and `e2` from Site B, with a single row for each dispatch event. The **grain** of a table is what one row represents. We want to retain this event grain, so the table still answers questions about individual dispatches.

A **fact table** records those events or associated measurements. A **dimension table** supplies descriptive context for filtering or grouping them. Acme can store `e1` with `site_id = 'A'` in the fact table and look up the site description through that ID in a site dimension. The site name and region now occur once per site, however many dispatches the site makes. Other dimensions, such as a calendar with week and month columns, can supply additional context.

A **star schema** connects the central fact table directly to the dimensions a query uses. In this version the site dimension includes its region attributes. This is **denormalizing** the site hierarchy because sites in the same region repeat the region name. It trades repeated values for a direct join path. See [3.2.2 Normalization and denormalization](QA-3.2.2-normalization-1nf-3nf-and-denormalization.md#topic-3-2-2).

```text
Star with two possible dimensions

calendar_dim <- dispatch_fact -> site_dim
                                  site_id
                                  site_name
                                  region_code
                                  region_name
```

The arrows point from foreign keys in the fact to the dimension rows they identify. The runnable comparison focuses on the site branch. It uses one fixed site hierarchy for all three events and leaves out the calendar table.

| Site ID | Site name | Region code | Region name |
| --- | --- | --- | --- |
| A | Harbor | N | North |
| B | Hill | C | Central |
| C | Quayside | N | North |

For `e1`, the ID A selects one site dimension row and provides the grouping values N and North. For `e3`, the join takes the same route. The star query counts two for North and one for Central.

```sql
SELECT s.region_code, s.region_name, COUNT(*) AS dispatches
FROM star_dispatch AS f
JOIN star_site AS s ON s.site_id = f.site_id
GROUP BY s.region_code, s.region_name
ORDER BY s.region_code
```

The primary key on `star_site.site_id` gives each fact at most one matching site. The non-null foreign key gives every stored fact a match when the database enforces it. Those are the two properties that preserve row count through this join. A report driven by dispatches omits Quayside because it has no matching fact. To list every site, including quiet sites, start from the site dimension and left-join its dispatch counts. [3.1.3 JOIN types](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3)

## 9.2.1.2 Give the region one authoritative row

The repeated word North now appears only on the rows for Harbor and Quayside. It still has to change in both places. If the region has its own metadata or owner, Acme may want its region code and name to live together in one table.

A **snowflake schema** extends a dimension into related tables. In Acme's snowflake, the site still carries `region_code`. The name moves to a region dimension keyed by that code.

```text
Snowflake site branch

dispatch_fact -> site_dim -> region_dim
                 site_id      region_code
                 site_name    region_name
                 region_code
```

The fact still identifies Harbor by A. Harbor supplies N, and the region table supplies North. The following query follows that extra step. Each site belongs to one region in this model, so the second join also preserves the event grain.

```sql
SELECT r.region_code, r.region_name, COUNT(*) AS dispatches
FROM snow_dispatch AS f
JOIN snow_site AS s ON s.site_id = f.site_id
JOIN snow_region AS r ON r.region_code = s.region_code
GROUP BY r.region_code, r.region_name
ORDER BY r.region_code
```

When the region name changes, updating `snow_region` once changes what both sites display. The star loader can get the same result by building its flat site dimension from this authoritative hierarchy. One design can therefore serve the reporting interface while the underlying maintenance model uses another.

## 9.2.1.3 Compare what changes and what stays stable

Run [compare_dispatch_schemas.py](code/9.2.1/compare_dispatch_schemas.py) with `python code/9.2.1/compare_dispatch_schemas.py`. The example runs in memory with Python 3.13.11 and SQLite 3.45.1. It enables SQLite foreign key enforcement before opening the write transaction. Starting from the same three facts and site assignments in both schemas, it checks that the reports agree. It then simulates a partial star refresh that renames North only on Harbor's row. Quayside has no events, so today's dispatch result would miss the inconsistency. Grouping the sites by code and checking for more than one distinct label detects it. After the full rename, both reports show Northern 2 and Central 1. The star changed two site rows in total and the snowflake changed one region row.

The case for a star is a shorter query path and a dimension readers can browse without knowing the hierarchy's joins. The case for a snowflake is keeping shared hierarchy attributes in a single authoritative place, particularly when several dimensions need to reuse them. The extra join is work for an engine to plan and execute, but the toy check measures the answers and changed rows only. Actual scan bytes, memory, and elapsed time depend on the engine, stored data, and selected query. A short star join can still be expensive if it begins with a large fact scan.

A hierarchy refresh needs a definition of change. Renaming a label on region N can deliberately change the display of old rows. Moving a site from N to C raises a different question because people may need the region in effect when each dispatch happened. Both schema shapes can support that requirement once Acme records history. [9.2.3 Slowly changing dimensions](QA-9.2.3-slowly-changing-dimensions-scd-types.md#topic-9-2-3)

## 9.2.1.4 Try it yourself

A disputed dispatch `e4` reaches Acme's warehouse loader with an unresolved site. What happens if the fact loader inserts a site code with no matching dimension row? How could a separate “Unknown” region make the report more useful?

<details>
<summary>Worked answer</summary>

The enforced foreign key rejects a reference to a nonexistent site. If enforcement were absent, an inner join could drop the row and silently lower the count. Acme could keep it in a visible reject or pending queue until the site is resolved. If Acme is confident a valid dispatch occurred and needs the overall count immediately, it can explicitly assign a known unknown-site dimension row and report it under Unknown. It then needs a way to repair the assignment when the true site arrives.

</details>

Both layouts preserve one row per dispatch through the site joins. The next lesson tests what happens when the requested description can have several values per event, or the requested measure belongs to a different grain entirely. [9.2.2 Facts, dimensions, and grain](QA-9.2.2-facts-dimensions-and-grain.md#topic-9-2-2)

## 9.2.1.5 Complete runnable example

```python file=compare_dispatch_schemas.py
import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE star_site (
        site_id TEXT PRIMARY KEY NOT NULL,
        site_name TEXT NOT NULL,
        region_code TEXT NOT NULL,
        region_name TEXT NOT NULL
    );
    CREATE TABLE snow_region (
        region_code TEXT PRIMARY KEY NOT NULL,
        region_name TEXT NOT NULL
    );
    CREATE TABLE snow_site (
        site_id TEXT PRIMARY KEY NOT NULL,
        site_name TEXT NOT NULL,
        region_code TEXT NOT NULL REFERENCES snow_region(region_code)
    );
    CREATE TABLE star_dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES star_site(site_id)
    );
    CREATE TABLE snow_dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES snow_site(site_id)
    );

    INSERT INTO snow_region VALUES ('N', 'North'), ('C', 'Central');
    INSERT INTO snow_site VALUES
        ('A', 'Harbor', 'N'), ('B', 'Hill', 'C'), ('C', 'Quayside', 'N');
    INSERT INTO star_site
        SELECT s.site_id, s.site_name, s.region_code, r.region_name
        FROM snow_site AS s JOIN snow_region AS r USING (region_code);
    INSERT INTO star_dispatch VALUES ('e1', 'A'), ('e2', 'B'), ('e3', 'A');
    INSERT INTO snow_dispatch SELECT event_id, site_id FROM star_dispatch;
"""

STAR_REPORT = """
    SELECT s.region_code, s.region_name, COUNT(*) AS dispatches
    FROM star_dispatch AS f
    JOIN star_site AS s ON s.site_id = f.site_id
    GROUP BY s.region_code, s.region_name
    ORDER BY s.region_code
"""

SNOW_REPORT = """
    SELECT r.region_code, r.region_name, COUNT(*) AS dispatches
    FROM snow_dispatch AS f
    JOIN snow_site AS s ON s.site_id = f.site_id
    JOIN snow_region AS r ON r.region_code = s.region_code
    GROUP BY r.region_code, r.region_name
    ORDER BY r.region_code
"""


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        expected = [("C", "Central", 1), ("N", "North", 2)]
        assert db.execute(STAR_REPORT).fetchall() == expected
        assert db.execute(SNOW_REPORT).fetchall() == expected
        print("Both reports:", expected)

        with db:
            # Simulate a partial refresh of the repeated region label.
            db.execute("UPDATE star_site SET region_name = 'Northern' WHERE site_id = 'A'")
        inconsistency = db.execute("""
            SELECT region_code, COUNT(DISTINCT region_name)
            FROM star_site
            GROUP BY region_code
            HAVING COUNT(DISTINCT region_name) > 1
        """).fetchall()
        assert inconsistency == [("N", 2)]
        print("Region labels after partial star refresh:", inconsistency)

        with db:
            star_rows = db.execute(
                "UPDATE star_site SET region_name = 'Northern' "
                "WHERE region_code = 'N' AND region_name <> 'Northern'"
            ).rowcount
            snow_rows = db.execute(
                "UPDATE snow_region SET region_name = 'Northern' WHERE region_code = 'N'"
            ).rowcount
        renamed = [("C", "Central", 1), ("N", "Northern", 2)]
        assert db.execute(STAR_REPORT).fetchall() == renamed
        assert db.execute(SNOW_REPORT).fetchall() == renamed
        print("Published rename:", renamed)
        print("Star rows changed: 1 partial +", star_rows, "| Snowflake rows:", snow_rows)


if __name__ == "__main__":
    main()
```

## Sources

- [Microsoft Learn, Understand star schema and the importance for Power BI](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema#snowflake-dimensions). Describes the star relationship pattern, normalized dimension hierarchies, and the usability and storage trade-offs of flattening them.
- [Kimball Group, Snowflaked Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/snowflake-dimension/). Describes the transformation from a flattened hierarchy to related tables.
- [SQLite Foreign Key Support](https://www.sqlite.org/foreignkeys.html#fk_enable). Explains how SQLite enforces references and when to enable them.

Verified on: 2026-12-29
