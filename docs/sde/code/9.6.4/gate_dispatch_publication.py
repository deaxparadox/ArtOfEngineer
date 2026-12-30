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
