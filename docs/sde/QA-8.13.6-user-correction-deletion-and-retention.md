<a id="topic-8-13-6"></a>
# 8.13.6 User correction/deletion and retention

Sam changes the stored brief style from concise to detailed, then chooses Forget. A background process that captured the earlier preference finishes after the deletion. If “forget” removed the row without recording its revision, the old job can make the preference appear again.

## 8.13.6.1 Give correction and deletion a place in the same sequence

A **correction** changes the current version of a value. A **deletion** removes its availability and triggers coverage for any derived copies. **Retention** sets how long data is kept for a defined purpose. Guide assigns monotonic revisions within one tenant, subject, and memory key. Version 7 is concise, 8 is detailed, and 9 is a tombstone, a marker that records deletion with no current value. A new opt-in later can use a version above 9. A delayed write at 8 must lose to the deletion.

The application defines access checks on the correction or deletion endpoint and accounts for necessary retention exceptions separately from normal serving. A user-facing view should distinguish a current value, a record hidden because it expired, and a request whose downstream removal has not yet completed. Keep minimal version metadata only as long as needed for the stated purpose and delayed-delivery or restore ordering. Deletion of a value is a different action from expiry of the mechanism preventing its return.

## 8.13.6.2 Put the ordering rule in the database write

The sample uses a SQLite **upsert**, an insert that can update a row on key conflict. Its proposed version is `excluded.revision`. The database applies the update only if that version is newer than the stored one.

```sql
WHERE preference.revision < excluded.revision
RETURNING revision
```

At revision 9 the row’s payload and expiry are null. Applying 8 results in no returned row. Reading with `expires_at > now` makes a value expire at the exact boundary, even if a worker has not cleared it yet. The cleanup that removes expired data is separate from that read condition.

Run [apply_memory_lifecycle.py](code/8.13.6/apply_memory_lifecycle.py) with Python 3.13 and SQLite 3.35 or newer for `RETURNING`. The test used SQLite 3.45.1. The in-memory fixture assumes the events have already passed authorization and been issued by one application authority. It stores one current record per key, tests expiry before deleting, and shows an identically named user in another tenant keeps their own preference.

```python file=apply_memory_lifecycle.py
from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE preference (
    tenant TEXT NOT NULL, subject TEXT NOT NULL, key TEXT NOT NULL,
    revision INTEGER NOT NULL, value TEXT, expires_at INTEGER,
    PRIMARY KEY (tenant, subject, key)
);
"""


def apply(db, identity, revision, value, expiry):
    with db:
        row = db.execute("""
            INSERT INTO preference VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (tenant, subject, key) DO UPDATE
            SET revision = excluded.revision, value = excluded.value,
                expires_at = excluded.expires_at
            WHERE preference.revision < excluded.revision
            RETURNING revision
        """, (*identity, revision, value, expiry)).fetchone()
    return row is not None


def recall(db, identity, now):
    row = db.execute("""
        SELECT value FROM preference
        WHERE tenant = ? AND subject = ? AND key = ?
          AND value IS NOT NULL AND expires_at > ?
    """, (*identity, now)).fetchone()
    return row[0] if row else None


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        db.commit()
        identity = ("acme", "sam", "brief_style")
        other = ("other", "sam", "brief_style")
        assert apply(db, identity, 7, "concise", 90)
        assert apply(db, other, 7, "concise", 90)
        assert apply(db, identity, 8, "detailed", 100)
        assert recall(db, identity, 99) == "detailed"
        assert recall(db, identity, 100) is None
        assert apply(db, identity, 9, None, None)
        assert not apply(db, identity, 8, "detailed", 100)
        assert not apply(db, identity, 9, None, None)
        assert recall(db, identity, 80) is None
        assert recall(db, other, 80) == "concise"
        assert db.execute("""
            SELECT revision, value FROM preference WHERE tenant = 'acme'
        """).fetchone() == (9, None)
        print("revision 9 tombstone retained; corrected value gone; other tenant unaffected")


if __name__ == "__main__":
    main()
```

In a deployed system record a removal workflow for caches, summaries, indexes, and any retained audit projections. If restoring from a backup, reapply post-backup deletions and current authorization before exposing recovered data. Row deletion or logical filtering controls visibility through a data path. Removing bytes from all retained storage or sanitizing physical media has different verification requirements.

## 8.13.6.3 Try replaying an old backup

A backup holds value 7. The live service accepted tombstone 9 afterward. A restored worker starts before the deletion history is reconciled. What prevents 7 from being served?

**Worked answer.** Gate exposure on recovery through the latest authoritative deletion and permission state. If that state cannot be recovered yet, keep the restored path out of serving. With revision 9 applied, the older value cannot resume normal recall. Next, apply similar checks when the retrieved memory is questionable even without a deletion.

## Sources

- SQLite documents conditional conflict updates. [UPSERT](https://www.sqlite.org/lang_upsert.html)
- SQLite documents returning rows from a successful change. [RETURNING](https://www.sqlite.org/lang_returning.html)
- NIST describes media sanitization as a separate process for making access to target data infeasible. [SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final)

Verified on: 2026-12-29
