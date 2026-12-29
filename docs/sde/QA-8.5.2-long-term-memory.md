<a id="topic-8-5-2"></a>
# 8.5.2 Long-term memory: types and uses

In the middle of the Site A review, the coordinator tells Guide, “Please keep my future review briefs concise.” The following week they open a new conversation about another visit. The brief comes back long because Guide only looked at the new thread. Copying the previous transcript into every new thread would reopen old visits and could carry source material the coordinator can no longer read. Guide needs a way to retain this one preference and recall it only where it belongs.

## 8.5.2.1 Decide what should outlive the thread

**Long-term memory** here means information retained for authorized reuse across separate threads or runs. Decide what is worth remembering before choosing storage. In one commonly used taxonomy, **semantic memory** represents facts or preferences, **episodic memory** represents specific past events or experiences, and **procedural memory** represents rules or reusable ways of performing tasks. These terms describe what information does for the agent. A fact can live in a database row or be retrieved from text. A procedure can live in application code or a reviewed instruction bundle.

| Kind | Guide example | Reuse boundary |
| --- | --- | --- |
| Semantic | The coordinator requests concise review briefs | Use in future reviews for that authorized user |
| Episodic | The last Site A review was held pending a badge reissue | Retrieve an approved, dated event when the case is relevant |
| Procedural | Verify policy and a reviewer decision before preparing a draft | Apply a versioned, reviewed workflow |

The preference is suitable for an exact lookup by a known user and preference key. Events can be looked up by visit or date or searched by meaning when the user can't identify the event. A search index helps select candidates and still needs eligibility checks, as in [8.2.4](QA-8.2.4-vector-stores-pgvector-and-pinecone.md#topic-8-2-4). A saved account of a review is evidence about that past event. Current badge state and current Acme policy still come from their designated services. Similarly, recalled text can guide wording, while rules that confer permission remain in trusted application code or reviewed configuration.

## 8.5.2.2 Control what is written before worrying about recall

A write to memory has consequences beyond the current answer. “Keep this brief concise” might be a one-time instruction. “Please keep my future review briefs concise” expresses ongoing intent. Guide can confirm that interpretation through a settings control or explicit conversation policy, then accept a narrow typed update with provenance. **Provenance** records where the item came from and under what authority it was derived. A model may propose a memory candidate, but the application determines whether that kind of item can be retained and who may see it. Do not promote unverified facts, third-party prose, or assistant guesses into long-term user preferences.

A **namespace** identifies the scope under which data is stored and retrieved. Here Guide derives tenant and subject from an authenticated caller, then uses the known key `brief_style`. A real memory store should also track admission and changes, effective dates or record versions, and a retention policy. An immediate preference write gives the next thread a chance to see the change as soon as the database commit succeeds. Background memory extraction keeps work off the response path, but can lag or arrive out of order. Treat a background extraction as a candidate and recheck consent or retention before committing it.

```text
Authorized preference update -> scoped store
New thread -> current caller + key -> eligible value
Correction or forget -> revision gate -> recall changes
```

## 8.5.2.3 Keep a delayed update from undoing a correction

The first preference in the fixture is `detailed` at revision 1. The coordinator corrects it to `concise` at revision 2. The application assigns revisions before delivery so they reflect the accepted order for this key. A worker retry could deliver revision 1 after revision 2. Use the memory row's composite key of tenant, subject, and preference key to let SQLite arbitrate the update as one statement.

```sql
ON CONFLICT (tenant, subject, key) DO UPDATE SET
    value = excluded.value,
    revision = excluded.revision,
    expires_at = excluded.expires_at
WHERE excluded.revision > preference.revision
```

This fragment belongs to `apply_preference`. `excluded` denotes the incoming row that caused the key conflict. When revision 1 is retried, `1 > 2` is false and SQLite keeps `concise`. Ties are ignored under the fixture's contract that an assigned revision identifies one accepted event. In a live system detect conflicting content under the same revision. The retrieval query checks the same tenant and subject and uses an exclusive expiry boundary. At clock value 200 a record expiring at 200 is unavailable.

Forgetting is another ordered change. The fixture clears the value and records revision 3 to prevent the delayed revision 2 from recreating it. A retained deletion marker is called a **tombstone**. It carries only the key and enough metadata to prevent stale resurrection in this example. Design the lifetime of such markers with your actual retention rules, delayed job guarantees, and backup policy. Deny recall after removal across serving replicas, caches, indexes, and derived summaries. Removing a preference from the next prompt only changes that prompt. [6.10.5](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5) and [6.10.6](QA-6.10.6-poisoned-source-content.md#topic-6-10-6) illustrate analogous visibility and retirement problems.

Run `python code/8.5.2/remember_preference.py` with Python 3.13. The lab used SQLite 3.45.1 through the standard-library driver. The script writes to a temporary SQLite file, closes and reopens it for later sessions, and uses illustrative clock values. Its scope and events are trusted fixture inputs. It runs no model or background worker. [remember_preference.py](code/8.5.2/remember_preference.py)

```python file=remember_preference.py
"""Store a cross-thread preference with a revision and expiry."""

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Scope:
    tenant: str
    subject: str


@dataclass(frozen=True)
class PreferenceEvent:
    revision: int
    style: str | None
    expires_at: int | None


SCHEMA = """
CREATE TABLE preference (
    tenant TEXT NOT NULL,
    subject TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT,
    revision INTEGER NOT NULL,
    expires_at INTEGER,
    PRIMARY KEY (tenant, subject, key)
)
"""


def apply_preference(db, scope, event):
    db.execute(
        """
        INSERT INTO preference (tenant, subject, key, value, revision, expires_at)
        VALUES (?, ?, 'brief_style', ?, ?, ?)
        ON CONFLICT (tenant, subject, key) DO UPDATE SET
            value = excluded.value,
            revision = excluded.revision,
            expires_at = excluded.expires_at
        WHERE excluded.revision > preference.revision
        """,
        (scope.tenant, scope.subject, event.style, event.revision, event.expires_at),
    )


def recall_preference(db, scope, now):
    row = db.execute(
        """
        SELECT value FROM preference
        WHERE tenant = ? AND subject = ? AND key = 'brief_style'
          AND value IS NOT NULL
          AND (expires_at IS NULL OR expires_at > ?)
        """,
        (scope.tenant, scope.subject, now),
    ).fetchone()
    return row[0] if row is not None else None


def main():
    caller = Scope("acme", "coordinator-17")
    first = PreferenceEvent(1, "detailed", 200)
    correction = PreferenceEvent(2, "concise", 200)
    forget = PreferenceEvent(3, None, None)

    with TemporaryDirectory() as directory:
        path = Path(directory) / "guide_memory.sqlite"
        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            db.execute(SCHEMA)
            apply_preference(db, caller, first)
            apply_preference(db, caller, correction)

        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            apply_preference(db, caller, first)
            assert recall_preference(db, caller, 150) == "concise"
            assert recall_preference(db, Scope("other", caller.subject), 150) is None
            assert recall_preference(db, Scope("acme", "coordinator-18"), 150) is None
            assert recall_preference(db, caller, 200) is None
            print("Across sessions:", recall_preference(db, caller, 150))
            print("At expiry:", recall_preference(db, caller, 200))
            apply_preference(db, caller, forget)

        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            apply_preference(db, caller, correction)
            assert recall_preference(db, caller, 150) is None
            print("After forgetting and replay:", recall_preference(db, caller, 150))


if __name__ == "__main__":
    main()
```

The run recalled `concise` after reopening and retrying revision 1. It verified that different tenant and user scopes received no preference, expiry hid the value at the boundary, and a delayed correction could not undo forgetting. Production evaluation should check memory candidate precision, scope and freshness at retrieval, and the correctness of the eventual answer. A successful recall of the wrong user's preference or an outdated fact is a failure.

## 8.5.2.4 Recall the right item before packing the prompt

The same coordinator now asks, “What happened last time we had to reissue a badge?” A preference lookup alone cannot answer a question about experience. Guide first limits the search to episodes the caller may read. If the visit identity is known, load the event by key. Otherwise search the scoped collection for badge reissues, then compare the event dates with the meaning of “last time.” Ranking by similarity to the phrase “reissue a badge” can favor an older event with matching wording. Attach the event date and source reference once the correct candidate has been verified. Keep the result labeled as history when the rest of the response concerns the current visit.

The retrieved event and the concise preference can both enter the [thread projection in 8.5.1](QA-8.5.1-short-term-memory.md#topic-8-5-1) for this turn. One provides evidence for an answer, and the other affects presentation. If the retrieval fails or finds only an ambiguous older case, the preference is still usable and the badge history remains unconfirmed. Log which memory key or evidence reference influenced the response so a correction can be traced to either the stored value, its selection, or the model's use of it. Reserve space for the current authoritative evidence before adding old examples or personalization.

## 8.5.2.5 Try it when the current task overrides the preference

Guide recalls the coordinator's preference for concise briefs. In the current conversation the coordinator requests a detailed explanation for training new reviewers. Which value controls the response, and what should Guide retain?

**Worked answer.** The explicit request controls this brief. Keep the durable preference unless the user intends to update it. That lets one conversation differ from the default without changing future work. If Guide later retrieves a detailed historical brief as an example, it still evaluates whether the example fits the present task and access scope. The next lesson checks how different sources name these same axes of scope, content, and lifetime.

## Sources

- Sumers et al., revised 2024. Describes working, episodic, semantic, and procedural memory as distinct parts of an agent architecture. [Cognitive Architectures for Language Agents, §4.1](https://arxiv.org/html/2309.02427v3#S4.SS1)
- Documents cross-thread stores organized by namespace and key. [LangChain, Long-term memory](https://docs.langchain.com/oss/python/langchain/long-term-memory)
- Specifies conflict targets, incoming values, and conditional updates. [SQLite, UPSERT](https://sqlite.org/lang_upsert.html)
- Documents transactions and the connection context manager for the Python 3.13 library used in the lab. [Python 3.13, sqlite3](https://docs.python.org/3.13/library/sqlite3.html)

Verified on: 2026-12-28
