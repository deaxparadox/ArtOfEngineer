import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta

FIRST = date(2026, 12, 28)
SECOND = date(2026, 12, 29)
STOP = date(2026, 12, 30)


@dataclass(frozen=True)
class Manifest:
    ref: str
    expected: int
    events: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class DayBuild:
    day: str
    version: str
    counts: tuple[tuple[str, int], ...]


ARCHIVE = {
    FIRST: Manifest("28-r2", 4, (("e1", "A"), ("e2", "B"), ("e3", "A"), ("e8", "B"))),
    SECOND: Manifest("29-r2", 2, (("e10", "B"), ("e11", "A"))),
}

SCHEMA = """
    CREATE TABLE active (day TEXT PRIMARY KEY NOT NULL, version TEXT NOT NULL);
    CREATE TABLE counts (
        day TEXT NOT NULL,
        site TEXT NOT NULL,
        dispatches INTEGER NOT NULL,
        PRIMARY KEY (day, site)
    );
    INSERT INTO active VALUES
        ('2026-12-28', '28-r1/counts-v1'),
        ('2026-12-29', '29-r1/counts-v1'),
        ('2026-12-30', '30-r1/counts-v1');
    INSERT INTO counts VALUES
        ('2026-12-28', 'A', 1), ('2026-12-28', 'B', 2),
        ('2026-12-29', 'A', 1), ('2026-12-30', 'B', 9);
"""


def build_range(start, stop, archive):
    if start >= stop:
        raise ValueError("Expected a nonempty half-open day range")
    outputs = []
    for offset in range((stop - start).days):
        day = start + timedelta(days=offset)
        manifest = archive.get(day)
        if manifest is None:
            raise ValueError(f"Missing source manifest for {day}")
        ids = {event for event, _ in manifest.events}
        if len(ids) != len(manifest.events) or len(ids) != manifest.expected:
            raise ValueError(f"Incomplete or duplicated dispatch input for {day}")
        totals = Counter(site for _, site in manifest.events)
        outputs.append(DayBuild(str(day), f"{manifest.ref}/counts-v1", tuple(sorted(totals.items()))))
    return outputs


def publish_range(db, outputs, expected):
    db.execute("BEGIN IMMEDIATE")
    try:
        for build in outputs:
            previous = db.execute(
                "SELECT version FROM active WHERE day = ?", (build.day,)
            ).fetchone()
            if previous == (build.version,):
                continue
            if previous != (expected[build.day],):
                raise ValueError(f"Published version changed for {build.day}")
            db.execute("DELETE FROM counts WHERE day = ?", (build.day,))
            db.executemany(
                "INSERT INTO counts VALUES (?, ?, ?)",
                [(build.day, site, count) for site, count in build.counts],
            )
            db.execute("UPDATE active SET version = ? WHERE day = ?", (build.version, build.day))
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def read_report(db):
    return db.execute("SELECT * FROM counts ORDER BY day, site").fetchall()


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.executescript(SCHEMA)
        old_report = read_report(db)
        observed = dict(db.execute("SELECT day, version FROM active"))

        try:
            build_range(FIRST, STOP, {FIRST: ARCHIVE[FIRST]})
        except ValueError:
            assert read_report(db) == old_report
            print("A missing 29 December manifest prevented publication.")
        else:
            raise AssertionError("Expected missing day to fail staging")

        outputs = build_range(FIRST, STOP, ARCHIVE)
        stale = {**observed, str(SECOND): "stale-observation"}
        try:
            publish_range(db, outputs, stale)
        except ValueError:
            assert read_report(db) == old_report
            assert dict(db.execute("SELECT day, version FROM active")) == observed
            print("A stale 29 December version rolled back both days.")
        else:
            raise AssertionError("Expected stale version to fail publication")

        publish_range(db, outputs, observed)
        new_report = read_report(db)
        assert new_report == [
            (str(FIRST), "A", 2), (str(FIRST), "B", 2),
            (str(SECOND), "A", 1), (str(SECOND), "B", 1),
            (str(STOP), "B", 9),
        ]
        publish_range(db, outputs, observed)
        assert read_report(db) == new_report
        print("Published report:", new_report)


if __name__ == "__main__":
    main()
