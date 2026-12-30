import sqlite3
from contextlib import closing
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory


def backup_database(source, destination):
    uri = source.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as live:
        with closing(sqlite3.connect(destination)) as copy:
            live.backup(copy)


def verify(database, objects, expected):
    uri = database.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("database integrity failed")
        observed = db.execute("SELECT job, object FROM jobs ORDER BY job").fetchall()
    expected_rows = [(job, filename) for job, (filename, _) in sorted(expected.items())]
    if observed != expected_rows:
        raise ValueError("restored job set mismatches the manifest")
    for job, filename in observed:
        path = objects / filename
        if not path.is_file():
            raise ValueError(f"missing object for {job}")
        if path.read_bytes() != expected[job][1]:
            raise ValueError(f"wrong object contents for {job}")
    return len(observed)


def expect_failure(database, objects, manifest, reason):
    try:
        verify(database, objects, manifest)
    except ValueError as error:
        assert str(error) == reason
    else:
        raise AssertionError(f"expected review: {reason}")


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        source = root / "live.sqlite"
        archive = root / "backup.sqlite"
        restored = root / "restore"
        restored.mkdir()
        objects = restored / "objects"
        objects.mkdir()
        with closing(sqlite3.connect(source)) as db, db:
            db.execute("CREATE TABLE jobs (job TEXT PRIMARY KEY, object TEXT NOT NULL)")
            db.execute("INSERT INTO jobs VALUES ('F-1042', 'invoice-1042.txt')")
        backup_database(source, archive)
        with closing(sqlite3.connect(source)) as db, db:
            db.execute("INSERT INTO jobs VALUES ('F-1043', 'invoice-1043.txt')")
        target = Path(copy2(archive, restored / "jobs.sqlite"))
        manifest = {"F-1042": ("invoice-1042.txt", b"synthetic invoice F-1042\n")}
        expect_failure(target, objects, manifest, "missing object for F-1042")
        (objects / "invoice-1042.txt").write_bytes(b"synthetic invoice F-1043\n")
        expect_failure(target, objects, manifest, "wrong object contents for F-1042")
        (objects / "invoice-1042.txt").write_bytes(manifest["F-1042"][1])
        assert verify(target, objects, manifest) == 1
    print("Restore verified one job and object. Missing and mismatched content were rejected.")


if __name__ == "__main__":
    main()
