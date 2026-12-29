<a id="topic-9-2-3"></a>
# 9.2.3 Slowly changing dimensions (SCD types)

Site A moves from North to Central effective at 09:07 UTC. Its dispatcher reports that two parcels left before the move, including one whose scanner only reconnects afterward. Finance asks for dispatches credited to the region responsible when each parcel left. Today's regional manager asks for all dispatches from the sites she manages now. Both reports use the same dispatch events. They need different site descriptions.

## 9.2.3.1 Decide when a change should affect old facts

In the [site dimension from 9.2.1](QA-9.2.1-star-vs-snowflake-schemas.md#topic-9-2-1), suppose Acme keeps one row for A and overwrites its region with Central. Every fact linked to A now appears under Central. This gives the manager her view of the fleet and can also be suitable for fixing a typo on a label. It cannot tell Finance whether a particular dispatch took place while Site A belonged to North.

A **slowly changing dimension (SCD)** is a way to handle changes to the descriptive attributes linked to facts. “Slowly” describes the typical cadence relative to event loads. In this example the region changes once, while dispatches continue to arrive. The design decision is about the meaning of the attribute and the historical question it must answer. Acme can choose different treatments for different attributes on the same site dimension.

| Type | Action on a change | What Acme can ask |
| --- | --- | --- |
| 0 | Keep an original value | Which region first opened this site? |
| 1 | Overwrite the value | How do old dispatches group under the latest assignment or corrected label? |
| 2 | Close the old version and add a version row | Which region was assigned to this site when a dispatch occurred? |
| 3 | Keep an additional attribute, such as previous region | How do the totals compare under the current and previous assignments? |

A Type 3 dimension with `current_region` and `previous_region` could answer a before-and-after comparison across two assignments. After another move, the two columns retain the most recent pair only. They also lack a per-event assignment unless Acme adds separate logic and enough historical data. Finance needs the applicable version for each event, including events that arrive long after the assignment changes. Acme uses Type 2 for `region`.

## 9.2.3.2 Give each valid period its own key

Site A keeps its **durable key**, `site_id = 'A'`, across changes. Each dimension version gets a warehouse-issued **surrogate key**, `site_key`, that identifies one dimension row. Site B stays in Central. Minutes are offsets from 09:00 UTC in one fixture, and the site assignments are known for all minutes starting at 0.

| Site key | Site ID | Region | Valid from | Valid to, exclusive |
| --- | --- | --- | ---: | --- |
| 1 | A | North | 0 | 7 |
| 2 | B | Central | 0 | Open |
| 3 | A | Central | 7 | Open |

A **half-open interval** includes its start and excludes its end. At minute 7, version 1 has just expired and version 3 has just begun, so the boundary has exactly one assignment. In the database, the open end is `NULL`. Here Acme accepts changes once effective, so the one open row is the latest current assignment.

The code closes the existing version and inserts the replacement in one transaction. These two statements are an excerpt from `move_site`, after it checks that the site exists, the change moves the effective time forward, and no loaded facts on the open version would require a different assignment.

```python
db.execute("UPDATE site_version SET valid_to = ? WHERE site_key = ?", (effective, key))
db.execute(
    "INSERT INTO site_version(site_id, region, valid_from) VALUES (?, ?, ?)",
    (site_id, region, effective),
)
```

For A, the update sets key 1's end to 7, and the insert creates key 3 with start 7 and an open end. Key 1 stays in the table, so existing dispatch facts linked to it retain their description. The example uses a **unique partial index**, a uniqueness check on just the rows matching a condition, to enforce at most one open row per site. A check constraint also rejects a closed period whose end is at or before its start. Those constraints cover duplicate open rows and invalid individual intervals. Acme relies on the transaction and its append-only change path to construct adjacent intervals. Imported history or retroactive edits need additional overlap and gap checks.

## 9.2.3.3 Use the scan time to select the version

The lookup reads both the site ID and the event's scan time. Its result must be a single version key before the pipeline can write the fact.

```sql
SELECT site_key
FROM site_version
WHERE site_id = ? AND valid_from <= ?
  AND (valid_to IS NULL OR ? < valid_to)
```

The last two parameters are bound to the same event minute. At minute 7, the predicate `7 < 7` is false for key 1. Key 3 qualifies because it starts at 7 and has no end. For a late delivery of `e5`, the minute used in the query is 6 even though the event arrives at 09:14. Key 3 starts too late, and the relevant row is key 1. Using an inclusive end would give two matches at minute 7. Using the currently open row without testing event time would incorrectly assign `e5` to Central.

| Event | Site | Occurred at | Arrived at | Stored key | At dispatch |
| --- | --- | --- | --- | ---: | --- |
| `e1` | A | 09:02 | 09:03 | 1 | North |
| `e2` | B | 09:04 | 09:06 | 2 | Central |
| `e3` | A | 09:07 | 09:12 | 3 | Central |
| `e5` | A | 09:06 | 09:14 | 1 | North |

The lab adds `e5` as a distinct dispatch to the three-event input from 9.1. Four facts join directly to the three version rows by their stored keys. Finance gets two dispatches for Central and two for North. For the manager's view, first join each fact to its recorded version to recover the durable site ID, then join by that ID to the open version. She gets four dispatches in Central. Joining facts to all versions on the durable ID alone would multiply each A event.

## 9.2.3.4 Change history deliberately

Run [version_dispatch_sites.py](code/9.2.3/version_dispatch_sites.py) with `python code/9.2.3/version_dispatch_sites.py`. The SQLite example was run with Python 3.13.11 and SQLite 3.45.1. Besides checking both reporting views and the minute-7 boundary, it tries a change to an unrecognized region. The update closes the current version first, then the insert fails. Rolling back the transaction restores the open version. The script rejects an event with no matching version and leaves the fact table unchanged. In a pipeline that must publish immediately, a tracked unknown member can keep counts available until the authoritative site record arrives. Its facts then need to be re-evaluated.

Consider a change received at 09:20 that was actually effective at 09:08. The lab adds `e6` at minute 9 and checks this case. The loader declines the append because that event is already tied to the version the change would close. A loader that supports such a correction must update the effective periods, find the facts whose keys would change, and rebuild any affected report aggregates. This is **restatement**, a deliberate revision of previously loaded results. To reproduce what a report showed *before* that correction, Acme also needs the original publication or versioned data that tracks when the system learned each change. The effective-time range in this example records when a region assignment applied.

Acme serves the two reporting views by traversing the same Type 2 rows. Other designs optimize for different workloads. In the Kimball Toolkit's numbering, Type 4 moves a group of frequently changing attributes, such as a site capacity profile, into a separate profile dimension whose key is stored alongside the site key on facts. Type 5 adds a current profile reference on the base dimension so readers can find the latest profile directly. Type 6 adds a current-value attribute to the Type 2 rows and refreshes it across versions. Type 7 explicitly supports both historical and current links through a version key and a durable key. These designs add either another relationship or a repeated value to maintain. The reporting interface should name which grouping it exposes.

## 9.2.3.5 Try it yourself

Suppose Acme learns that Site A's first move to Central was effective at 09:05 instead of 09:07. Assume the four primary example events are already loaded, and the later `e6` is outside this exercise. Which dispatches change region in the historical report, and what happens to the current-region report?

<details>
<summary>Worked answer</summary>

End A's North version at minute 5 and begin its Central version at minute 5. `e1` still belongs to North because it occurred at minute 2. `e5` occurred at minute 6 and now belongs to Central, so Acme has to resolve and update its stored dimension key. `e3` remains in Central, and `e2` is unaffected because it belongs to Site B. The corrected historical report shows North 1 and Central 3. Today's region assignment of both sites remains Central, so the current-region report still shows Central 4.

</details>

A region on a dispatch can mean the region in effect when the parcel left or the region a manager owns today. Pick that meaning before counting. The join should make the choice visible to the reader.

## 9.2.3.6 Complete runnable example

```python file=version_dispatch_sites.py
import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE site_version (
        site_key INTEGER PRIMARY KEY,
        site_id TEXT NOT NULL,
        region TEXT NOT NULL CHECK (region IN ('North', 'Central')),
        valid_from INTEGER NOT NULL,
        valid_to INTEGER,
        CHECK (valid_to IS NULL OR valid_from < valid_to),
        UNIQUE (site_id, valid_from)
    );
    CREATE UNIQUE INDEX one_open_version
        ON site_version(site_id) WHERE valid_to IS NULL;
    CREATE TABLE dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        occurred INTEGER NOT NULL,
        site_key INTEGER NOT NULL REFERENCES site_version(site_key)
    );
    INSERT INTO site_version(site_id, region, valid_from)
    VALUES ('A', 'North', 0), ('B', 'Central', 0);
"""

SITE_AT_EVENT = """
    SELECT site_key
    FROM site_version
    WHERE site_id = ? AND valid_from <= ?
      AND (valid_to IS NULL OR ? < valid_to)
"""

HISTORICAL_REPORT = """
    SELECT v.region, COUNT(*)
    FROM dispatch AS f
    JOIN site_version AS v ON v.site_key = f.site_key
    GROUP BY v.region
    ORDER BY v.region
"""

CURRENT_REPORT = """
    SELECT current.region, COUNT(*)
    FROM dispatch AS f
    JOIN site_version AS recorded ON recorded.site_key = f.site_key
    JOIN site_version AS current
      ON current.site_id = recorded.site_id AND current.valid_to IS NULL
    GROUP BY current.region
    ORDER BY current.region
"""


def move_site(db, site_id, region, effective):
    with db:
        current = db.execute(
            "SELECT site_key, valid_from FROM site_version "
            "WHERE site_id = ? AND valid_to IS NULL",
            (site_id,),
        ).fetchone()
        if current is None or effective <= current[1]:
            raise ValueError("Expected an existing site and a later effective minute")
        key, _ = current
        affected = db.execute(
            "SELECT 1 FROM dispatch WHERE site_key = ? AND occurred >= ? LIMIT 1",
            (key, effective),
        ).fetchone()
        if affected is not None:
            raise ValueError("Existing dispatches require restatement")
        db.execute("UPDATE site_version SET valid_to = ? WHERE site_key = ?", (effective, key))
        db.execute(
            "INSERT INTO site_version(site_id, region, valid_from) VALUES (?, ?, ?)",
            (site_id, region, effective),
        )


def record_dispatch(db, event_id, site_id, occurred):
    with db:
        matches = db.execute(SITE_AT_EVENT, (site_id, occurred, occurred)).fetchall()
        if len(matches) != 1:
            raise ValueError("Expected exactly one site version at event time")
        (site_key,) = matches[0]
        db.execute(
            "INSERT INTO dispatch VALUES (?, ?, ?)",
            (event_id, occurred, site_key),
        )


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        record_dispatch(db, "e1", "A", 2)
        record_dispatch(db, "e2", "B", 4)
        move_site(db, "A", "Central", 7)
        record_dispatch(db, "e3", "A", 7)  # Received at minute 12.
        record_dispatch(db, "e5", "A", 6)  # Received at minute 14.

        assignments = db.execute(
            "SELECT event_id, site_key FROM dispatch ORDER BY event_id"
        ).fetchall()
        assert assignments == [("e1", 1), ("e2", 2), ("e3", 3), ("e5", 1)]
        historical = db.execute(HISTORICAL_REPORT).fetchall()
        current = db.execute(CURRENT_REPORT).fetchall()
        assert historical == [("Central", 2), ("North", 2)]
        assert current == [("Central", 4)]
        print("Event-to-version keys:", assignments)
        print("Regions at dispatch:", historical, "| current regions:", current)

        try:
            move_site(db, "A", "Unrecognized", 20)
        except sqlite3.IntegrityError:
            assert db.execute(SITE_AT_EVENT, ("A", 20, 20)).fetchall() == [(3,)]
            assert db.execute(CURRENT_REPORT).fetchall() == current
            print("Invalid change rolled back. Site A still has version 3.")
        else:
            raise AssertionError("Expected the region constraint to reject the change")

        record_dispatch(db, "e6", "A", 9)
        try:
            move_site(db, "A", "North", 8)  # After the last move and before e6.
        except ValueError as error:
            assert error.args == ("Existing dispatches require restatement",)
            assert db.execute(SITE_AT_EVENT, ("A", 9, 9)).fetchall() == [(3,)]
            print("Backdated change requires restatement.")
        else:
            raise AssertionError("Expected the backdated change to be refused")

        try:
            record_dispatch(db, "unknown-site", "D", 5)
        except ValueError:
            assert db.execute("SELECT COUNT(*) FROM dispatch").fetchone() == (5,)
            print("Unresolved site stayed out of the published facts.")
        else:
            raise AssertionError("Expected dispatch with no site version to fail")


if __name__ == "__main__":
    main()
```

## Sources

- [Kimball Group, Slowly Changing Dimensions](https://www.kimballgroup.com/2008/08/slowly-changing-dimensions/). Describes overwriting, versioning, and adding attributes for alternate historical views. August 2008.
- [Kimball Group, Design Tip #152 Slowly Changing Dimension Types 0, 4, 5, 6 and 7](https://www.kimballgroup.com/2013/02/design-tip-152-slowly-changing-dimension-types-0-4-5-6-7/). Defines the original-value policy and profile and hybrid methods. February 2013.
- [Kimball Group, Late Arriving Facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/late-arriving-fact/) and [Late Arriving Dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/late-arriving-dimension/). Explain lookup by event-time context, unresolved members, and retroactive restatement.
- [SQLite Partial Indexes](https://www.sqlite.org/partialindex.html#unique_partial_indexes). Documents uniqueness for the subset of rows selected by the index predicate.

Verified on: 2026-12-29
