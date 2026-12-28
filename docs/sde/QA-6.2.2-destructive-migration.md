<a id="topic-6-2-2"></a>
# 6.2.2 Destructive migration

Guide's question traffic is steady, but a policy editor opens the approval history for a published manual and gets an error. The deployment changed how Guide stores source approvals. Someone offers to redeploy yesterday's binary. Then the database owner confirms that the migration committed a column drop. What could redeploying the old binary restore, and what evidence would Guide still be missing?

This is a hypothetical Guide incident. The field at risk is the editor's exact approval note for an immutable source revision. Guide stored it as `approval_note`, while the replacement representation stores only a summary decision. The current authorization and publication state live separately. Distinguish which surfaces depend on the missing field before deciding which traffic to stop.

## 6.2.2.1 Find the exact change that committed

Start by asking whether the migration is still in flight, failed before commit, or completed in the database serving affected requests. Check the migration record, the actual table definition on the writer, and the timing of the first failing reads. A **schema migration** changes the database structure or representation used by the application. Here it is **destructive** because it removes values that the new representation cannot reconstruct. A true approval flag cannot tell you what an editor wrote.

If the column still exists and the data is intact, inspect incompatible readers, routing, and any migration lock before choosing a remedy. If the drop committed, the old code would still expect the missing field. Adding a nullable column can restore the shape of the table, but its existing rows begin with missing notes. Calling that restoration would leave the editor with a page that loads and no evidence for what was approved.

Pause the remaining migration rollout and any automated jobs that would propagate the missing state. Preserve the current database, deployment timeline, and backup or log coverage. In this exercise, suspend approval actions that need the original evidence and allow independent question reads only after verifying that their current publication and authorization checks are intact. If a path needs the missing evidence to enforce access, keep that path unavailable until the evidence or another authoritative decision can be verified.

## 6.2.2.2 Preserve the changes that happened after the backup

The backup and the live database describe different points in time. The exercise gives you this history.

```text
01:45  snapshot has Acme 7 and Beta 7 with their notes
01:58  Acme 8 is published with its own note
02:00  migration commits the approval_note column drop
02:02  Beta 7 is intentionally deleted
02:04  editor reports the missing approval history
```

Replacing the live database with the 01:45 snapshot would bring back Acme 7's note, lose the accepted Acme 8 revision, and bring back the deleted Beta row. Restore into an isolated database first. With an appropriate base backup and a continuous archive of its write-ahead log, PostgreSQL can replay changes up to a chosen recovery point. Its **write-ahead log** records database changes used for recovery. This approach is called **point-in-time recovery**. If the log covers 01:58 through just before the destructive commit, that isolated copy can contain Acme 8's original note as well. It still predates the intentional Beta deletion. Extract and reconcile the affected values against the live ledger before considering any move of production traffic.

Without that log coverage, recover only the notes supported by the snapshot or another authoritative record, using the full `(tenant, source_id, revision)` identity. Acme and Beta both use `manual` as the local source ID. A join that omits the tenant can attach another organization's evidence. A join that omits the revision can put an old approval on a changed document. Keep a list of unresolved revisions and hold their approval-history-dependent operations until the evidence is recovered or the product owner arranges a fresh review. Never present that new review as the original note.

GitLab's 2017 database-incident report describes an accidental production deletion and a recovery from a six-hour-old backup after other backup or replication paths proved unusable. In the Guide drill, “the backup job exists” has the same practical weakness. Ask when a restore last succeeded and what interval and artifacts it actually covers.

## 6.2.2.3 Rehearse a repair that joins on revision identity

The local experiment opens two in-memory SQLite databases. `live` is the working copy and `snapshot` is a separate copy populated by Python's `Connection.backup`. The outer `closing` contexts close the two connections when the exercise ends. The inner `with live` blocks commit pending changes on a normal exit and roll them back on an exception. Commit the initial two revision records before copying. Then publish Acme 8, mark Acme 7 superseded, drop the note column, and delete Beta 7. SQLite's `DROP COLUMN` removes the column and its stored values from the table. The example adds a nullable replacement after the drop. Both surviving rows now have `NULL` in that field.

The repair stages the snapshot's note values in a temporary table. Its primary key admits at most one note per source revision. The following SQL fragment is the update from that staged table. `live` refers to the current row, and `old` refers to the candidate note from the snapshot.

```sql
UPDATE source_revision AS live
SET approval_note = old.approval_note
FROM pre_drop_notes AS old
WHERE live.tenant = old.tenant AND live.source_id = old.source_id
  AND live.revision = old.revision AND live.approval_note IS NULL
```

When `live` is Acme 7, all three identity fields match a staged note, so the update fills that one field and keeps the current superseded state. Acme 8 has no staged note and stays unresolved. Beta 7 exists only in the snapshot, so the update has no live row to change for it. The `IS NULL` condition protects values already recovered or supplied through a verified path. The cursor's `rowcount` reports one row changed on the first run and zero on the second. A production repair needs authenticated, scoped source records and a way to coordinate the repair with active writers. If note values can change in place, the immutable-revision assumption fails and the merge needs version or provenance checks for the note itself.

Run this example from `docs/sde` with `python code/6.2.2/recover_approval_notes.py`. It uses Python 3.13 and SQLite 3.35 or newer for `DROP COLUMN`, and was run against SQLite 3.45.1. It checks the committed drop and re-add, exact-value recovery, retry behavior, and preservation of newer live state. Both databases exist only in memory. The exercise does not run PostgreSQL point-in-time recovery or measure a production restore. [recover_approval_notes.py](code/6.2.2/recover_approval_notes.py)

```python file=recover_approval_notes.py
"""Recover exact notes for surviving Guide revisions in a local SQLite drill."""

from contextlib import closing
import sqlite3


RECOVER_NOTES = """
UPDATE source_revision AS live
SET approval_note = old.approval_note
FROM pre_drop_notes AS old
WHERE live.tenant = old.tenant AND live.source_id = old.source_id
  AND live.revision = old.revision AND live.approval_note IS NULL
"""


def main() -> None:
    with closing(sqlite3.connect(":memory:")) as live, closing(
        sqlite3.connect(":memory:")
    ) as snapshot:
        live.execute("""
            CREATE TABLE source_revision (
                tenant TEXT NOT NULL,
                source_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                state TEXT NOT NULL,
                approval_note TEXT NOT NULL,
                PRIMARY KEY (tenant, source_id, revision)
            )
        """)
        live.executemany(
            "INSERT INTO source_revision VALUES (?, ?, ?, ?, ?)",
            [
                ("acme", "manual", 7, "published", "Reviewed Acme scope"),
                ("beta", "manual", 7, "published", "Reviewed Beta scope"),
            ],
        )
        live.commit()
        live.backup(snapshot)

        with live:
            live.execute("""
                UPDATE source_revision SET state = 'superseded'
                WHERE tenant = 'acme' AND source_id = 'manual' AND revision = 7
            """)
            live.execute("""
                INSERT INTO source_revision VALUES
                    ('acme', 'manual', 8, 'published', 'Reviewed revised scope')
            """)

        live.execute("ALTER TABLE source_revision DROP COLUMN approval_note")
        with live:
            live.execute("DELETE FROM source_revision WHERE tenant = 'beta'")
        live.execute("ALTER TABLE source_revision ADD COLUMN approval_note TEXT")
        assert live.execute("SELECT approval_note FROM source_revision").fetchall() == [
            (None,), (None,)
        ]

        live.execute("""
            CREATE TEMP TABLE pre_drop_notes (
                tenant TEXT NOT NULL,
                source_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                approval_note TEXT NOT NULL,
                PRIMARY KEY (tenant, source_id, revision)
            )
        """)
        notes = snapshot.execute(
            "SELECT tenant, source_id, revision, approval_note FROM source_revision"
        ).fetchall()
        with live:
            live.executemany("INSERT INTO pre_drop_notes VALUES (?, ?, ?, ?)", notes)
            restored = live.execute(RECOVER_NOTES).rowcount
            restored_on_retry = live.execute(RECOVER_NOTES).rowcount
            assert (restored, restored_on_retry) == (1, 0)

        rows = live.execute("""
            SELECT tenant, source_id, revision, state, approval_note
            FROM source_revision
            ORDER BY tenant, source_id, revision
        """).fetchall()
        assert rows == [
            ("acme", "manual", 7, "superseded", "Reviewed Acme scope"),
            ("acme", "manual", 8, "published", None),
        ]
        print("Restored Acme 7. Acme 8 still needs evidence. Beta stays deleted.")


if __name__ == "__main__":
    main()
```

## 6.2.2.4 Verify the repair before declaring recovery

Check the list of affected revisions against three outcomes. A note was restored from exact evidence, a revision was intentionally deleted, or its original note remains unrecovered. Verify that newly accepted edits still exist and that the approval view and permissions behave correctly for recovered and unresolved revisions. Give stakeholders the affected interval, what has been restored, what is still missing, and the owner of that remaining work.

To prevent a repeat, separate reader cutover from destructive cleanup. The [migration-path lesson](QA-5.11.4-migration-path-when-constraints-change.md#topic-5-11-4) develops the sequence. If the replacement intentionally keeps less information, make who depends on the old evidence and how long it must remain available an explicit design decision. Verify a restore in isolation and reconcile records added and deleted after its recovery point before allowing the old representation to be removed.

## 6.2.2.5 Try it with a better restore point

A database owner restores a copy to just before the column drop. It contains both Acme revisions and Beta 7. The incident lead proposes switching traffic to the copy immediately because the missing field now exists. What will your check report, and what would you propose?

**Worked answer.** The copy has a better evidence boundary because it includes the actual Acme 8 note. It still includes Beta 7 because its deletion occurred later. It may also miss other accepted changes after that recovery point. Use the copy to recover the exact notes for surviving revisions, and reconcile with the current database before any wider cutover. Verify that Acme 8 keeps its current state, now with its own original note, and that Beta remains deleted. Report both the recovered field values and the preserved live changes.

Recovery succeeds when it brings back the missing evidence while honoring the work accepted since the restore point.

## Sources

- SQLite reference. `DROP COLUMN` behavior and constraints. [ALTER TABLE](https://sqlite.org/lang_altertable.html#alter_table_drop_column)
- Python 3.13 standard library. Backup between SQLite connections and transaction handling. [sqlite3](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Connection.backup)
- PostgreSQL 19 documentation. Restoring a base backup and replaying archived write-ahead logs to a stopping point. [Continuous Archiving and Point-in-Time Recovery](https://www.postgresql.org/docs/19/continuous-archiving.html)
- GitLab (2017). First-party account of an accidental deletion and the recovery path that was actually available. [GitLab.com database incident](https://about.gitlab.com/blog/gitlab-dot-com-database-incident/)

Verified on: 2026-12-28
