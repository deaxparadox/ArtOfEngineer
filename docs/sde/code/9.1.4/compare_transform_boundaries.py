import sqlite3
from contextlib import closing

EXPORT = (
    ("e1", " a01 ", 2, "contact-p17"),
    ("e2", "B01", 4, "contact-p18"),
    ("e3", "A01", 7, "contact-p19"),
)
SITE_MAP = {"A01": "A", "B01": "B"}


def extract(export):
    return [(event, code, minute) for event, code, minute, _contact in export]


def load_etl(db, extracted):
    rows = [
        (event, SITE_MAP[code.strip(" ").upper()], minute)
        for event, code, minute in extracted
    ]
    with db:
        db.executemany("INSERT INTO etl VALUES (?, ?, ?)", rows)


def stage_elt(db, extracted):
    with db:
        db.executemany("INSERT INTO stage VALUES (?, ?, ?)", extracted)


def publish_elt(db):
    with db:
        db.execute("DELETE FROM elt")
        db.execute("""
            INSERT INTO elt
            SELECT s.event_id, a.site, s.minute
            FROM stage AS s
            LEFT JOIN aliases AS a ON a.code = UPPER(TRIM(s.code))
        """)


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute(
                "CREATE TABLE stage ("
                "event_id TEXT PRIMARY KEY, code TEXT, minute INTEGER)"
            )
            db.execute("CREATE TABLE aliases (code TEXT PRIMARY KEY, site TEXT)")
            db.executemany("INSERT INTO aliases VALUES (?, ?)", SITE_MAP.items())
            for table in ("etl", "elt"):
                db.execute(
                    f"CREATE TABLE {table} ("
                    "event_id TEXT PRIMARY KEY, site TEXT NOT NULL, minute INTEGER)"
                )

        extracted = extract(EXPORT)
        load_etl(db, extracted)
        stage_elt(db, extracted)
        publish_elt(db)
        etl = db.execute("SELECT * FROM etl ORDER BY event_id").fetchall()
        elt = db.execute("SELECT * FROM elt ORDER BY event_id").fetchall()
        assert etl == elt == [("e1", "A", 2), ("e2", "B", 4), ("e3", "A", 7)]
        print("ETL and ELT published:", elt)

        unknown = extract((("e4", "X99", 8, "contact-p20"),))
        try:
            load_etl(db, unknown)
        except KeyError as error:
            print("ETL rejected before load:", error.args[0])
        else:
            raise AssertionError("Expected ETL to reject the unknown site")

        stage_elt(db, unknown)
        try:
            publish_elt(db)
        except sqlite3.IntegrityError:
            assert db.execute("SELECT * FROM elt ORDER BY event_id").fetchall() == elt
            assert db.execute("SELECT code FROM stage WHERE event_id = 'e4'").fetchone() == (
                "X99",
            )
            print("ELT retained X99 in staging and kept the previous output")
        else:
            raise AssertionError("Expected ELT publication to reject the unknown site")


if __name__ == "__main__":
    main()
