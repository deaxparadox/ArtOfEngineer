<a id="topic-9-6-4"></a>
# 9.6.4 Data-quality checks

Acme expects four dispatches in a sealed export. The staged dataset has four rows, so a total-count check passes. One Site B record is a second copy of `e2`, and `e8` is missing. When someone fixes that batch, a different mistake sends a valid Site B row to Site A. The rows still look individually plausible. The report needs checks that can see the difference.

## 9.6.4.1 Choose evidence for the report's actual claims

A **data-quality check** tests whether a dataset meets a requirement such as valid values, unique records, complete input coverage, or acceptable freshness. Start with what the report promises. Acme says the 28 December publication counts each dispatch once at the correct site. It also publishes an average wait based only on measured waits. A row with an unknown wait still represents a departure. See [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1).

The typed input check from [9.3.4](QA-9.3.4-validation-with-pydantic-and-pandera-concept.md#topic-9-3-4) answers whether one record has the required fields and types. Here the passing input has four typed rows. The Acme contract also needs the declared event day, a known site, and a nonnegative measured wait. Uniqueness checks the grain of one row per dispatch ID, so the two copies of `e2` are visible even when the total stays four.

| Check | What Acme uses as evidence | Failure in the scenario |
| --- | --- | --- |
| Validity | Allowed day and wait range | A negative wait or wrong day's row reaches staging |
| Referential integrity | The known set of site IDs | A row refers to a site Acme cannot resolve |
| Uniqueness | Distinct event IDs in the publication's scope | `e2` appears twice |
| Reconciliation | Expected counts per site in the source manifest | Site B loses a row to Site A |
| Freshness | When the intended live manifest was sealed | Yesterday's or an old incomplete refresh is served as current |

**Referential integrity** means a reference points to an entity that exists in the agreed lookup. **Reconciliation** compares derived output with an independent source of evidence. In the fixture, the manifest expected A=2 and B=2 before the transformation ran. A totals check built from the same staged data would only repeat its error. Even independent site counts can miss a swap of two events that keeps both totals unchanged. When the decision needs stronger evidence, compare IDs and fields against the pinned source. Checks about consistency can show what agrees. They cannot prove a scanner told the truth.

## 9.6.4.2 Separate publish blockers from informative warnings

The lab runs the following checks after reading a typed fixture. It collects failures so an operator can see multiple problems before deciding whether to publish.

```python
sites = Counter(row.site for row in rows)
if len({row.event_id for row in rows}) != len(rows):
    blockers.append("duplicate event IDs")
if sites != Counter(manifest.expected_by_site):
    blockers.append("counts differ from source manifest")
```

For the repeated `e2`, the first condition compares three distinct IDs with four rows. The site counts still agree, so only uniqueness catches the problem. For the misassigned `e8`, the rows have four distinct IDs and use known site identifiers. The observed site counts are A=3 and B=1. The reconciliation fails, and the report keeps serving its previous valid revision.

The lab treats stale data as a blocker for the live report. It checks that the manifest seal time is no more than 15 minutes old and has already occurred. A backfill would compare against the selected historical snapshot and its promised coverage instead of applying this live freshness budget. Finally, the lab warns when more than 20 percent of the dispatch rows lack a wait. It finds one missing wait out of four rows, or 25 percent. The dispatch count can still publish, and the warning tells the supervisor about the coverage of the wait metric. Those thresholds are choices for the fictional report. They come from separate requirements for its counts and measurements.

## 9.6.4.3 Verify the gate with plausible bad inputs

Run [gate_dispatch_publication.py](code/9.6.4/gate_dispatch_publication.py) with `python code/9.6.4/gate_dispatch_publication.py`. It was tested with Python 3.13.11 and returns the decision inputs, blockers and warnings, from synthetic records. The script shows a valid batch with a wait coverage warning and three independent blockers for a duplicate, a site-count mismatch, and a stale manifest. It exercises the checks in memory. In production the publisher needs to enforce the gate for the exact staged version it publishes, following [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3). Checking one copy and promoting a later unchecked copy would reopen the failure.

A useful report of a failed check includes the dataset and interval, the check name, the observed value, the expected value, and enough evidence to find the affected records. For a source with unusually few rows, an operator can compare its sealed input with prior periods to decide whether the drop is expected. Historical averages make useful alerts once weekly or seasonal patterns are understood. A low volume by itself may simply be a quiet day.

## 9.6.4.4 Try it yourself

A merge swaps the sites on `e1` and `e2`. Both IDs are unique, both sites exist, and the counts by site remain A=2 and B=2. Which checks would catch this? What else might be wrong in the published dashboard?

<details>
<summary>Worked answer</summary>

The checks in the lab would miss the swap. Reconcile the site for each event against the selected source and its authoritative mapping. The fleet still has the same total wait, but Site A inherits the wrong 12-minute wait and Site B inherits the wrong 2-minute wait. Checks at fleet or site-count grain are too coarse to establish the site assignment and its effect on per-site waits.

</details>

Reconciliation is easier when Acme can see the committed changes to the source, including rows that disappeared. [9.6.5 Change data capture](QA-9.6.5-change-data-capture-cdc-concept.md#topic-9-6-5)

## 9.6.4.5 Complete runnable example

```python file=gate_dispatch_publication.py
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone

DAY = date(2026, 12, 28)
SEAL = datetime(2026, 12, 29, 0, 5, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 29, 0, 10, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Dispatch:
    event_id: str
    day: date
    site: str
    wait: int | None


@dataclass(frozen=True)
class Manifest:
    day: date
    sealed_at: datetime
    expected_by_site: dict[str, int]


GOOD = (
    Dispatch("e1", DAY, "A", 2),
    Dispatch("e2", DAY, "B", 12),
    Dispatch("e3", DAY, "A", 6),
    Dispatch("e8", DAY, "B", None),
)


def check_batch(rows, manifest, known_sites, now):
    blockers = []
    warnings = []
    sites = Counter(row.site for row in rows)
    if len({row.event_id for row in rows}) != len(rows):
        blockers.append("duplicate event IDs")
    if any(row.day != manifest.day for row in rows):
        blockers.append("wrong report day")
    if sites.keys() - known_sites:
        blockers.append("unknown site")
    if any(row.wait is not None and row.wait < 0 for row in rows):
        blockers.append("negative wait")
    if sites != Counter(manifest.expected_by_site):
        blockers.append("counts differ from source manifest")
    if not timedelta(0) <= now - manifest.sealed_at <= timedelta(minutes=15):
        blockers.append("live manifest outside freshness budget")
    missing = sum(row.wait is None for row in rows)
    if rows and missing / len(rows) > 0.20:
        warnings.append(f"missing waits: {missing}/{len(rows)}")
    return blockers, warnings


def main():
    manifest = Manifest(DAY, SEAL, {"A": 2, "B": 2})
    known_sites = {"A", "B"}
    failures, warnings = check_batch(GOOD, manifest, known_sites, NOW)
    assert failures == [] and warnings == ["missing waits: 1/4"]
    print("Report can publish with warning:", warnings)

    duplicate = (*GOOD[:-1], GOOD[1])
    assert len(duplicate) == len(GOOD)
    assert check_batch(duplicate, manifest, known_sites, NOW)[0] == ["duplicate event IDs"]

    misplaced = (*GOOD[:-1], replace(GOOD[-1], site="A"))
    assert check_batch(misplaced, manifest, known_sites, NOW)[0] == [
        "counts differ from source manifest"
    ]
    assert check_batch(GOOD, manifest, known_sites, NOW + timedelta(minutes=11))[0] == [
        "live manifest outside freshness budget"
    ]
    print("Duplicate, wrong site totals, and stale manifest each blocked publication.")


if __name__ == "__main__":
    main()
```

## Sources

- [dbt Developer Hub, Data Tests](https://docs.getdbt.com/docs/build/data-tests). Describes uniqueness, non-null values, accepted values, and reference tests.
- [dbt Developer Hub, Source Freshness](https://docs.getdbt.com/docs/deploy/source-freshness). Explains using source timestamps and freshness thresholds to determine whether data can be served.
- [Python 3.13 datetime](https://docs.python.org/3.13/library/datetime.html). Documents timezone-aware timestamps and duration comparisons used in the freshness check.

Verified on: 2026-12-30
