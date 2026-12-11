<a id="topic-3-2-5"></a>

# 3.2.5 Soft deletes and audit columns

An acme editor deletes Guide, then realizes a processing job still refers to it. The editor wants the document off ordinary screens immediately, but also wants a way to undo the mistake. A week later another editor creates a replacement using Guide's old external key. Now the first editor asks to restore the original.

Keeping the row makes undo possible. It also creates new questions: which queries must ignore it, whether its old name is reserved, what its children mean, and what evidence survives another update. We will work through those questions before deciding what the word "deleted" promises.

**Scope:** [3.2.5 Soft deletes and audit columns](README.md#topic-3-2-5): logical deletion, active-row reads, deletion and restoration transitions, active-only uniqueness, child references, creation/update attribution, transactionally recorded history, audit limitations, and eventual physical purge. All documents, actors, and events are hypothetical fixtures.

**Prerequisites:** [3.2.1 Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1), [3.2.2 Normalization](QA-3.2.2-normalization-1nf-3nf-and-denormalization.md#topic-3-2-2), and [3.2.4 Multi-tenancy](QA-3.2.4-multi-tenancy-tenant-id-schema-per-tenant-and-rls.md#topic-3-2-4). SQL was executed with PostgreSQL 18.1 and the test driver with CPython 3.13.11. The example uses a fresh schema, standard-library Python, and psql in a disposable PostgreSQL container. It does not extend or migrate an earlier fixture.

## 3.2.5.1 Separate disappearance from physical removal

A physical delete removes a row from the table's logical contents. A soft delete instead changes the row so the application treats it as inactive while retaining its identity and data. A retained inactive row is often called a tombstone. Neither description means that every old byte, backup, or derived copy has disappeared.

For Guide, use deleted_at=NULL to mean active and a non-NULL timestamp to mean inactive. deleted_by records the asserted application actor responsible for the transition. A Boolean flag could express active/inactive, but the timestamp also lets a later process compare the deletion with a chosen retention cutoff.

```text
active: deleted_at is NULL
       |
       | soft delete
       v
retained: deleted_at has a timestamp
       |
       +-- restore --> active, if current rules permit
       |
       +-- purge ----> document row absent
```

These are business states in the document service. PostgreSQL does not infer them from the column name. The application, queries, constraints, and maintenance process have to agree on their meaning.

The fixture begins with acme/1 Guide, external key guide-v1; acme/2 Draft, key draft-v1; and other/1 Private, also key guide-v1. Processing job acme/101 references acme/1. Tenant and document together still identify a document, exactly as in the previous lesson.

## 3.2.5.2 Make the ordinary read path mean active documents

A lookup by identity still finds a tombstone. Adding deleted_at does not change what a SELECT asks. The normal listing needs the active predicate as well as tenant scope.

We give that common read a name using a view, a stored query definition. This declaration appears in the complete setup below:

```sql
CREATE VIEW lifecycle.active_documents WITH (security_invoker=true) AS
    SELECT * FROM lifecycle.documents WHERE deleted_at IS NULL;
```

The view returns no Guide after its soft deletion, while the underlying documents table still contains it. security_invoker makes PostgreSQL apply the invoking role's underlying permissions and row policies. The tenant policy from 3.2.4 remains in force, so acme's view cannot turn into other's document list merely by omitting a tenant filter.

This fixture deliberately lets doc_app read its own base rows for restoration and support workflows. Consequently the view is a convenient ordinary-read path, not a privilege barrier preventing that role from seeing tombstones. A stricter product could expose separate read and restore interfaces with narrower privileges. An application convention must not be described as enforced denial.

Carry the predicate into joins, counts, exports, and workers. The retained processing job can still join to Guide through documents. Joining it to active_documents instead finds no eligible active parent after deletion. This is not a foreign-key inconsistency; it is a difference in what the query asks.

With outer joins, place an active-child condition according to the result you need. A condition in the join can preserve a parent that has no active child; filtering the joined child afterward can discard the parent's retained row. Revisit the left-join walkthrough in [3.1.3](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3) before using a cleanup predicate mechanically.

## 3.2.5.3 Make deletion one conditional transition

The editor's authorized tenant and actor are installed transaction-locally as in 3.2.4. For the SQL fragments in this lesson, run as doc_app inside a transaction with app.tenant_id set to acme and app.actor_id set to alice. The complete demo supplies that setup explicitly.

Here is the deletion statement:

```sql
UPDATE lifecycle.documents SET deleted_at=statement_timestamp()
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NULL
RETURNING doc_id,deleted_by;
```

Before it runs, Guide is active and the predicate admits its row. The database trigger we will construct stamps the actual deletion actor and statement time. The statement returns `1|alice`. The active view now contains only Draft, but a direct tenant-scoped base-table read still finds two document rows.

Repeat the same statement. Guide's deleted_at is no longer NULL, so no row qualifies. Nothing is updated and no row-trigger audit event is added. This conditional transition avoids refreshing the original deletion time and actor whenever a client retries after losing a response.

An empty RETURNING result does not tell the application whether the document was missing, already deleted, or outside its visible scope. Choose the endpoint's response semantics deliberately; a zero-row result is not automatically proof of one particular condition. Do not make unauthorized resources observable merely to give a more detailed error.

A read followed later by an unconditional update is weaker reasoning than this single predicate. The condition belongs in the write that changes state. Concurrent updates and isolation need further investigation in [3.4 Transactions and concurrency](README.md#topic-3-4); the tests here reproduce sequential retries, not a concurrent race. This operation also does not supply optimistic locking for simultaneous content edits merely because it has an updated_at field.

## 3.2.5.4 Decide whether a deleted document keeps its name

Guide is now hidden. The second editor wants a new document, acme/3 Replacement, with the same guide-v1 external key. There are two coherent policies: reserve the key while any retained row owns it, or require uniqueness only among active documents. The choice changes restoration behavior.

Our fixture chooses active-only uniqueness. A partial unique index enforces uniqueness for rows satisfying its predicate:

```sql
CREATE UNIQUE INDEX live_document_key
    ON lifecycle.documents (tenant_id, external_key)
    WHERE deleted_at IS NULL;
```

Initially acme/1 participates in that index. Another active acme document cannot claim guide-v1. Once Guide is soft-deleted, it no longer satisfies the predicate, so acme/3 may take that active key. other's guide-v1 remains independent because tenant_id is part of the indexed identity.

This does not free the document ID. The full primary key `(tenant_id,doc_id)` still covers active rows and tombstones. Jobs continue to identify original acme/1, not whichever current row has external key guide-v1. A stable internal identity and a reusable lookup name are different promises.

A tempting alternative is UNIQUE(tenant_id,external_key,deleted_at). Under PostgreSQL's default unique-constraint NULL treatment, multiple active rows can have NULL deleted_at without conflicting. That does not express "one active owner." The partial predicate states the desired set directly. A primary/unique key suitable for foreign-key references is a separate consideration: the processing job references the complete document primary key, not an active-only key.

Restoring the original clears its deletion marker:

```sql
UPDATE lifecycle.documents SET deleted_at=NULL
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NOT NULL
RETURNING doc_id,deleted_at IS NULL;
```

If no replacement claimed guide-v1, the row rejoins the active set and returns `1|t`, where t is psql's true value. Its identity and job reference remain unchanged. If acme/3 now owns that name, the restore fails with a uniqueness violation. The database must reject the conflicting state even if an application checked earlier and thought the name was free.

The product must resolve that conflict: decline restoration, restore under a newly chosen external key in the same update, or adopt another authorized workflow. Silently deleting the replacement or merging two document identities would invent a policy the user did not ask for. Keeping names reserved while tombstones remain would avoid this particular conflict, at the cost of withholding those names until purge or another explicit release.

## 3.2.5.5 Explain what creation and update columns actually remember

The editor asks who deleted Guide and when. We now need more than an active flag. The row carries these current metadata fields:

| Fields | Meaning in this implementation |
| --- | --- |
| created_at, created_by | Creation statement time and asserted application actor |
| updated_at, updated_by | Most recent INSERT or UPDATE statement time and actor |
| deleted_at, deleted_by | Current deletion transition; both NULL while active |

A CHECK requires the deletion fields to be NULL together or non-NULL together. The runtime role cannot write creation/update metadata directly: its INSERT and UPDATE grants name only the permitted business fields and deletion marker. A trigger supplies the metadata before the database checks the final row.

A trigger is a function the database calls automatically for a specified operation. This one runs BEFORE each inserted or updated document row. In its function, NEW is the proposed row, OLD is the previous row for an update, and TG_OP names the operation. The function first reads the transaction's actor assertion and raises an error if it is missing or empty.

For an INSERT, the trigger stamps creation time and actor and starts the row active. For an UPDATE, it preserves the original creation fields and rejects a change to the document's identity. Then it distinguishes the deletion transition. This is a guided fragment from that UPDATE branch, not a standalone function:

```sql
IF OLD.deleted_at IS NULL AND NEW.deleted_at IS NOT NULL THEN
    NEW.deleted_at := statement_timestamp();
    NEW.deleted_by := actor;
ELSIF NEW.deleted_at IS NULL THEN
    NEW.deleted_by := NULL;
ELSE
    NEW.deleted_at := OLD.deleted_at;
    NEW.deleted_by := OLD.deleted_by;
END IF;
```

The assignment operator `:=` sets a field in the proposed row. Follow Guide through the branches. On deletion, OLD has NULL and NEW has a timestamp, so the first branch records alice and the statement time. On restoration, NEW is NULL, so the second branch clears deleted_by. Editing an already-deleted row takes the last branch: its original deletion actor and time survive, while updated_by can record bob's later correction.

After those branches, the trigger always stamps updated_at and updated_by and returns NEW for PostgreSQL to store. That means `SET title=title` is still an audited SQL update in this design. updated_at does not promise the title meaningfully changed, and it is not a complete edit history. If ordinary content editing should reject inactive documents, put the active condition in that write path or enforce a stronger access rule; this support-oriented base-table role can edit retained rows.

The timestamp type timestamptz represents a time instant; PostgreSQL renders it in the session's time zone rather than preserving the writer's original zone label. statement_timestamp() records the start of the statement, not its eventual commit time. CURRENT_TIMESTAMP and now() instead report the start of the transaction. A long transaction can contain several statements, so choose the meaning before choosing the function.

Do not infer total event order or a concurrency version from wall-clock timestamps. Several rows can share a statement timestamp, time precision is finite, and timestamps do not say which transaction committed first. When an update needs a version check, design an explicit version or locking protocol rather than treating a display timestamp as one automatically.

## 3.2.5.6 Keep evidence of earlier states without promising too much

After Guide is restored, deleted_at and deleted_by are NULL again. The current row no longer tells us that alice deleted it earlier. Similarly, updated_by records only the latest updater. Audit columns summarize current metadata; an audit history records earlier events separately.

We add document_events, with an event ID, tenant/document identity, action, actor assertion, database login, statement time, and before/after row snapshots. JSONB is PostgreSQL's structured JSON storage type; to_jsonb converts the row record into a value whose named fields the reader can inspect later. For a title correction, old_row contains Guide and new_row contains Revised.

The AFTER row trigger observes the row after stamping and classifies its transition. INSERT becomes created; an active-to-deleted update becomes soft_deleted; a deleted-to-active update becomes restored; other updates become updated; a physical DELETE becomes purged. Its local variables begin empty for each invocation, so a create has no old snapshot and a purge has no new snapshot.

```text
UPDATE Guide
      |
      v
BEFORE trigger stamps proposed row
      |
      v
store row and run AFTER audit trigger
      |
      v
COMMIT both changes, or ROLLBACK both
```

The event insert occurs in the same transaction as the document change. A later rollback removes both effects. If recording an event fails, the document mutation must not appear committed without it. The test suite rolls back a deletion and observes both Guide active again and no added audit event.

The runtime needs to change documents without being allowed to rewrite history. We therefore use a narrowly scoped SECURITY DEFINER audit function, which executes with its owner's privileges to insert the event. It names the audit table explicitly, fixes search_path to trusted pg_catalog followed by pg_temp, and has PUBLIC execution privileges revoked in the setup transaction. The runtime has SELECT on its tenant's events but no INSERT, UPDATE, or DELETE privilege on that table.

As in 3.2.4, privilege context matters. The event table's owner is trusted and normally bypasses its RLS; the definer function relies on that access to write. The runtime itself sees only its tenant through an event-read policy. This is a controlled privilege path, not a general permission for the runtime to alter audit rows.

actor_id remains an application assertion. The shared role can change app.actor_id just as it can change app.tenant_id; the service must authorize both and protect its SQL execution. session_user records the original database login, such as doc_app, even inside the definer function. It helps distinguish the login from the asserted human actor, but cannot prove which human held an application session.

Nor is this ledger immutable. An owner or sufficiently privileged administrator can change its data or trigger configuration. It records covered document writes, not reads, rejected attempts, or changes to processing_jobs. No-op UPDATEs are recorded; retries matching no rows are not. A generated event ID is a convenient identifier, not gap-free evidence or proof of global commit order. Stronger forensic requirements need an explicitly designed external trust and retention boundary.

## 3.2.5.7 Follow retained references into workers and eventual purge

Guide's job still references acme/1 after soft deletion. Foreign-key ON DELETE behavior responds to physical deletion; changing deleted_at is an UPDATE that does not remove the referenced key. Soft deletion therefore does not automatically cascade through jobs, memberships, or other derived state.

That is useful for retaining job provenance, but the worker must decide whether an inactive parent is eligible for new work. The fixture demonstrates the distinction: a join from jobs to documents still returns one job; a join to active_documents returns zero after deletion. Neither query can retract text a worker already read before the transition. If cancellation or prevention of publication is required, design that workflow and its race handling explicitly.

A purge physically removes the retained row. Our application role has no DELETE privilege. A separate doc_purger role can delete only rows in its asserted tenant that are already tombstones. It cannot target active rows under its policies. It does not enforce a minimum retention age: a retention service must choose and authorize the cutoff, or the database interface must be strengthened to enforce one.

Physical removal of Guide is still blocked by the job's ON DELETE RESTRICT reference. The test observes a restrict violation; a foreign-key policy does not disappear because the parent is inactive. Draft has no job, so a privileged fixture transaction can soft-delete and purge it. Its audit rows remain because document_events intentionally has no foreign key back to documents.

This reveals a second retention problem. Purging a document row does not erase its old title from the audit snapshots. In this small experiment full rows make the mechanism visible; a real design must choose which fields belong in history and how long they survive. Retained snapshots, files, backups, caches, and search indexes need deliberate handling. Soft deletion is neither physical erasure nor evidence that a retention obligation has been met.

When cleanup spans a database and another system, a single SQL transaction does not automatically commit their changes together. A durable handoff and retry/reconciliation mechanism can help, as developed later in [4.8.1 Transactional outbox and inbox](README.md#topic-4-8-1). The deletion marker can block ordinary reads while cleanup proceeds, but only if every relevant path honors it. A restore also needs a policy for artifacts that were already removed.

Do not purge by reading eligible IDs and later unconditionally deleting them. A restore or new reference can change eligibility between those operations. Keep the deletion condition in the modifying statement and use an appropriate locking/isolation design where required. Our tests cover sequential state changes and constraint failures; they do not establish safety for a distributed worker racing with restore.

## 3.2.5.8 Run the complete lifecycle experiment

Save lifecycle.sql and lifecycle_demo.sql from this page and test_lifecycle.py from the appendix in one directory. This is an empty-database teaching fixture with fixed role and schema names, not a rerunnable production migration. The example deliberately omits user and tenant registries, broad document payloads, and external cleanup services.

Start a disposable PostgreSQL 18 container with temporary database storage:

```bash
# Use an unused name for this disposable fixture.
docker run --rm -d --network none \
  --name sde-deletion-lesson-325 \
  --tmpfs /var/lib/postgresql \
  -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker exec sde-deletion-lesson-325 pg_isready -U postgres
```

Repeat the readiness check until it reports accepting connections. The container has no network access or published ports. Trust authentication is confined to this disposable local experiment, not deployment guidance. The locally available postgres:18 image ran PostgreSQL 18.1; the tag can resolve differently later, so record the actual version when reproducing the checks.

The complete setup below declares the tables first, creates the two trigger functions, then installs their triggers before loading fixtures. It grants only selected write columns to doc_app, separates purge privileges, and keeps tenant policies on document, job, and event reads. The deleted-field CHECK complements the transition logic; it does not replace it.

```sql file=lifecycle.sql
BEGIN;
CREATE ROLE doc_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
CREATE ROLE doc_app LOGIN NOSUPERUSER NOBYPASSRLS;
CREATE ROLE doc_purger LOGIN NOSUPERUSER NOBYPASSRLS;
GRANT CREATE ON DATABASE postgres TO doc_owner;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SET ROLE doc_owner;
CREATE SCHEMA lifecycle AUTHORIZATION doc_owner;

CREATE TABLE lifecycle.documents (
    tenant_id text NOT NULL,
    doc_id integer NOT NULL,
    external_key text NOT NULL,
    title text NOT NULL,
    created_at timestamptz NOT NULL,
    created_by text NOT NULL,
    updated_at timestamptz NOT NULL,
    updated_by text NOT NULL,
    deleted_at timestamptz,
    deleted_by text,
    PRIMARY KEY (tenant_id, doc_id),
    CHECK ((deleted_at IS NULL) = (deleted_by IS NULL))
);
CREATE UNIQUE INDEX live_document_key
    ON lifecycle.documents (tenant_id, external_key)
    WHERE deleted_at IS NULL;
CREATE TABLE lifecycle.processing_jobs (
    tenant_id text NOT NULL,
    job_id integer NOT NULL,
    doc_id integer NOT NULL,
    PRIMARY KEY (tenant_id, job_id),
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES lifecycle.documents (tenant_id, doc_id)
        ON DELETE RESTRICT
);
CREATE INDEX jobs_by_document ON lifecycle.processing_jobs (tenant_id, doc_id);
CREATE TABLE lifecycle.document_events (
    event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id text NOT NULL,
    doc_id integer NOT NULL,
    action text NOT NULL CHECK
        (action IN ('created','updated','soft_deleted','restored','purged')),
    actor_id text NOT NULL,
    db_user name NOT NULL,
    recorded_at timestamptz NOT NULL,
    old_row jsonb,
    new_row jsonb
);

CREATE FUNCTION lifecycle.stamp_document() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    actor text := NULLIF(current_setting('app.actor_id', true), '');
BEGIN
    IF actor IS NULL THEN
        RAISE EXCEPTION 'actor context required' USING ERRCODE='22023';
    END IF;
    IF TG_OP='INSERT' THEN
        NEW.created_at := statement_timestamp();
        NEW.created_by := actor;
        NEW.deleted_at := NULL;
        NEW.deleted_by := NULL;
    ELSE
        IF NEW.tenant_id<>OLD.tenant_id OR NEW.doc_id<>OLD.doc_id THEN
            RAISE EXCEPTION 'document identity is immutable' USING ERRCODE='22023';
        END IF;
        NEW.created_at := OLD.created_at;
        NEW.created_by := OLD.created_by;
        IF OLD.deleted_at IS NULL AND NEW.deleted_at IS NOT NULL THEN
            NEW.deleted_at := statement_timestamp();
            NEW.deleted_by := actor;
        ELSIF NEW.deleted_at IS NULL THEN
            NEW.deleted_by := NULL;
        ELSE
            NEW.deleted_at := OLD.deleted_at;
            NEW.deleted_by := OLD.deleted_by;
        END IF;
    END IF;
    NEW.updated_at := statement_timestamp();
    NEW.updated_by := actor;
    RETURN NEW;
END;
$$;
CREATE TRIGGER stamp_document BEFORE INSERT OR UPDATE ON lifecycle.documents
    FOR EACH ROW EXECUTE FUNCTION lifecycle.stamp_document();

CREATE FUNCTION lifecycle.record_document() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    actor text := NULLIF(current_setting('app.actor_id', true), '');
    event_action text;
    before_row jsonb;
    after_row jsonb;
    row_tenant text;
    row_document integer;
BEGIN
    IF actor IS NULL THEN
        RAISE EXCEPTION 'actor context required' USING ERRCODE='22023';
    END IF;
    IF TG_OP='DELETE' THEN
        event_action := 'purged';
        before_row := to_jsonb(OLD);
        row_tenant := OLD.tenant_id;
        row_document := OLD.doc_id;
    ELSE
        after_row := to_jsonb(NEW);
        row_tenant := NEW.tenant_id;
        row_document := NEW.doc_id;
        IF TG_OP='INSERT' THEN
            event_action := 'created';
        ELSE
            before_row := to_jsonb(OLD);
            IF OLD.deleted_at IS NULL AND NEW.deleted_at IS NOT NULL THEN
                event_action := 'soft_deleted';
            ELSIF OLD.deleted_at IS NOT NULL AND NEW.deleted_at IS NULL THEN
                event_action := 'restored';
            ELSE
                event_action := 'updated';
            END IF;
        END IF;
    END IF;
    INSERT INTO lifecycle.document_events
        (tenant_id,doc_id,action,actor_id,db_user,recorded_at,old_row,new_row)
    VALUES (row_tenant,row_document,event_action,actor,session_user,
            statement_timestamp(),before_row,after_row);
    RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION lifecycle.stamp_document() FROM PUBLIC;
REVOKE ALL ON FUNCTION lifecycle.record_document() FROM PUBLIC;
CREATE TRIGGER record_document AFTER INSERT OR UPDATE OR DELETE
    ON lifecycle.documents FOR EACH ROW
    EXECUTE FUNCTION lifecycle.record_document();

SET LOCAL app.actor_id='fixture.bootstrap';
INSERT INTO lifecycle.documents (tenant_id,doc_id,external_key,title) VALUES
    ('acme',1,'guide-v1','Guide'), ('acme',2,'draft-v1','Draft'),
    ('other',1,'guide-v1','Private');
INSERT INTO lifecycle.processing_jobs VALUES ('acme',101,1);

ALTER TABLE lifecycle.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE lifecycle.documents FORCE ROW LEVEL SECURITY;
CREATE POLICY app_scope ON lifecycle.documents TO doc_app
    USING (tenant_id=NULLIF(current_setting('app.tenant_id',true),''))
    WITH CHECK (tenant_id=NULLIF(current_setting('app.tenant_id',true),''));
CREATE POLICY purge_read ON lifecycle.documents FOR SELECT TO doc_purger
    USING (tenant_id=NULLIF(current_setting('app.tenant_id',true),'')
           AND deleted_at IS NOT NULL);
CREATE POLICY purge_delete ON lifecycle.documents FOR DELETE TO doc_purger
    USING (tenant_id=NULLIF(current_setting('app.tenant_id',true),'')
           AND deleted_at IS NOT NULL);
ALTER TABLE lifecycle.document_events ENABLE ROW LEVEL SECURITY;
CREATE POLICY event_read ON lifecycle.document_events FOR SELECT TO doc_app
    USING (tenant_id=NULLIF(current_setting('app.tenant_id',true),''));
ALTER TABLE lifecycle.processing_jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY job_read ON lifecycle.processing_jobs FOR SELECT TO doc_app
    USING (tenant_id=NULLIF(current_setting('app.tenant_id',true),''));
CREATE VIEW lifecycle.active_documents WITH (security_invoker=true) AS
    SELECT * FROM lifecycle.documents WHERE deleted_at IS NULL;
GRANT USAGE ON SCHEMA lifecycle TO doc_app,doc_purger;
GRANT SELECT ON lifecycle.documents, lifecycle.active_documents,
    lifecycle.document_events, lifecycle.processing_jobs TO doc_app;
GRANT INSERT (tenant_id,doc_id,external_key,title)
    ON lifecycle.documents TO doc_app;
GRANT UPDATE (external_key,title,deleted_at) ON lifecycle.documents TO doc_app;
GRANT SELECT, DELETE ON lifecycle.documents TO doc_purger;
RESET ROLE;
COMMIT;
```

Load that setup as the administrator:

```bash
docker exec -i sde-deletion-lesson-325 \
  psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres < lifecycle.sql
```

The psql flags ignore startup customization, suppress routine messages, and stop on a SQL error. The setup transaction changes the effective role to doc_owner to create its objects, then returns to the administrator. Bootstrap actor fixture.bootstrap describes the fictional fixture loader, not a claimed human action.

The complete demo supplies tenant and actor context, deletes Guide, retries, restores it while its name is free, and inspects the resulting event actions. ROLLBACK leaves the fixture unchanged after the demonstration.

```sql file=lifecycle_demo.sql
BEGIN;
SET LOCAL app.tenant_id='acme';
SET LOCAL app.actor_id='alice';
SELECT count(*) FROM lifecycle.active_documents;
UPDATE lifecycle.documents SET deleted_at=statement_timestamp()
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NULL
RETURNING doc_id,deleted_by;
SELECT count(*) FROM lifecycle.active_documents;
WITH changed AS (
    UPDATE lifecycle.documents SET deleted_at=statement_timestamp()
    WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NULL
    RETURNING 1
) SELECT count(*) FROM changed;
UPDATE lifecycle.documents SET deleted_at=NULL
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NOT NULL
RETURNING doc_id,deleted_at IS NULL;
SELECT action FROM lifecycle.document_events WHERE doc_id=1 ORDER BY event_id;
ROLLBACK;
```

Run it as the ordinary runtime role:

```bash
docker exec -i sde-deletion-lesson-325 \
  psql -X -qAt -v ON_ERROR_STOP=1 -U doc_app -d postgres < lifecycle_demo.sql
```

-A requests unaligned columns and -t suppresses headings and footers. Observed output:

```text
2
1|alice
1
0
1|t
created
soft_deleted
restored
```

The first two counts are the active set before and after deletion. The zero belongs to the retry's changed-row count. The restored row reports a NULL deletion marker, and the three action names show why current columns and event history answer different questions. The full fixture's mutations are local, hypothetical correctness examples; no throughput or retention-period measurement is implied.

## 3.2.5.9 Try changing the restoration and retention rules

**Exercise 1.** Guide is deleted, then its delete request is retried by bob. Predict deleted_by and the number of soft_deleted events under the conditional statement. What changes if the retry removes `AND deleted_at IS NULL`?

**Solution.** The conditional retry changes no row, so deleted_by stays alice and only one soft_deleted event exists. With the guard removed, the trigger still preserves the original deletion metadata for an already-deleted row, but it stamps updated_by as bob and records an updated event. The final deletion state can be the same while write history and metadata differ. State idempotency does not automatically imply identical side effects for every statement.

**Exercise 2.** Guide is inactive and acme/3 now uses guide-v1. Propose a restoration update that preserves both document identities without violating active uniqueness. Explain what happens to processing job 101.

**Solution.** Choose an authorized, currently available external key for acme/1 and change external_key together with deleted_at=NULL in one update. The unique index remains the final arbiter if another writer takes that key. Job 101 still references acme/1 by its primary key; it must not be redirected to acme/3 merely because that row uses the old name. A successful restore does not by itself resume a job or reconstruct removed external artifacts.

**Exercise 3.** An operator purges Draft and says all its data is erased. Identify the counterexample in this schema and the information a stronger retention design must specify.

**Solution.** The purged audit event contains the old row, and earlier events can contain its title too. Specify which event fields may be retained, who may access them, and when they are removed or redacted. Include external files, derived search data, caches, and backups in the lifecycle design. The lesson's purge demonstrates row removal and retained history; it does not establish complete erasure.

**Exercise 4.** A long transaction modifies ten documents in one statement. Can updated_at establish their individual update order or commit order relative to another transaction? Would using event_id prove global commit order instead?

**Solution.** All ten rows can share a statement timestamp. The timestamp refers to statement start, not commit, and event IDs are allocated identifiers rather than a global commit clock. Another transaction can allocate identifiers and commit in a different order; rollbacks can leave gaps. Use a suitable concurrency/versioning or ordered-log design for the exact property required instead of inferring it from audit display fields.

**Exercise 5.** Soft-deleting Guide makes the active-parent worker query empty. A worker already loaded its content before deletion and publishes a summary afterward. Why does the query test not prove cancellation? Describe the next test to add.

**Solution.** The query checked eligibility at one moment; it did not coordinate in-flight work or publication. Build a controlled two-worker experiment that pauses after loading, commits deletion, then resumes publication. Decide whether the product permits completion, requires a final active/version check, or requires coordinated cancellation. Also test restoration against cleanup already in progress. These race tests and external cleanup paths are proposed exercises, not checks executed in this fixture.

## 3.2.5.10 Appendix: reproduce the lifecycle checks

Save the following as test_lifecycle.py. It requires only CPython 3.13's standard library, Docker, and the already initialized container. run_sql sends fixed fixture SQL to psql through standard input, with argument-list process execution and a twenty-second timeout. rows checks successful execution before comparing output, and rejected checks a failed statement's SQLSTATE, PostgreSQL's five-character condition code.

The codes exercised are 23505 for a uniqueness violation, 42501 for insufficient privilege, 22023 for the trigger's invalid-context error, and 23001 for the tested PostgreSQL 18.1 RESTRICT failure. Scope wraps ordinary tests in authorized-looking fixture context and ROLLBACK; those fixed settings are not a real authorization implementation. Purge-transition tests explicitly use an administrator session to change effective roles inside one uncommitted fixture transaction, allowing setup as doc_app and deletion as doc_purger without committing test data. The audit db_user value in those tests is therefore postgres, while ordinary doc_app connection tests record doc_app.

```bash
python3.13 test_lifecycle.py -q
```

```python file=test_lifecycle.py
import os
import subprocess
import unittest

CONTAINER = os.environ.get('SDE_DELETION_CONTAINER', 'sde-deletion-lesson-325')
DELETE_ONE = """UPDATE lifecycle.documents SET deleted_at=statement_timestamp()
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NULL"""
RESTORE_ONE = """UPDATE lifecycle.documents SET deleted_at=NULL
WHERE tenant_id='acme' AND doc_id=1 AND deleted_at IS NOT NULL"""


def run_sql(sql, role='doc_app'):
    return subprocess.run(
        ['docker','exec','-i',CONTAINER,'psql','-X','-qAt',
         '-v','ON_ERROR_STOP=1','-v','VERBOSITY=verbose',
         '-U',role,'-d','postgres'],
        input=sql, text=True, capture_output=True, timeout=20)


def scope(sql):
    return ("BEGIN; SET LOCAL app.tenant_id='acme'; "
            "SET LOCAL app.actor_id='alice'; " + sql + '; ROLLBACK;')


class LifecycleTests(unittest.TestCase):
    def rows(self, sql, role='doc_app'):
        result=run_sql(sql,role)
        self.assertEqual(result.returncode,0,result.stderr)
        return result.stdout.splitlines()

    def rejected(self, sql, state, role='doc_app'):
        result=run_sql(sql,role)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(state,result.stderr)

    def test_active_view_hides_retained_row(self):
        self.assertEqual(self.rows(scope(DELETE_ONE+"; SELECT title FROM lifecycle.active_documents ORDER BY doc_id; SELECT count(*) FROM lifecycle.documents")), ['Draft','2'])

    def test_conditional_delete_retry_records_one_transition(self):
        sql=("WITH changed AS ("+DELETE_ONE+" RETURNING 1) SELECT count(*) FROM changed; ")*2
        sql+="SELECT count(*) FROM lifecycle.document_events WHERE action='soft_deleted'"
        self.assertEqual(self.rows(scope(sql)), ['1','0','1'])

    def test_creation_preserved_and_update_attributed(self):
        sql="CREATE TEMP TABLE prior AS SELECT created_at,created_by FROM lifecycle.documents WHERE doc_id=1; "
        sql+=DELETE_ONE+"; SELECT d.created_at=p.created_at,d.created_by=p.created_by,d.updated_at>=d.created_at,d.updated_by,d.deleted_by FROM lifecycle.documents d CROSS JOIN prior p WHERE d.doc_id=1"
        self.assertEqual(self.rows(scope(sql)), ['t|t|t|alice|alice'])

    def test_restore_preserves_document_and_job_identity(self):
        sql=DELETE_ONE+'; '+RESTORE_ONE+"; SELECT count(*) FROM lifecycle.active_documents; SELECT doc_id FROM lifecycle.processing_jobs; SELECT action FROM lifecycle.document_events WHERE doc_id=1 ORDER BY event_id"
        self.assertEqual(self.rows(scope(sql)), ['2','1','created','soft_deleted','restored'])

    def test_live_key_cannot_be_reused_while_active(self):
        self.rejected(scope("INSERT INTO lifecycle.documents (tenant_id,doc_id,external_key,title) VALUES ('acme',3,'guide-v1','Replacement')"),'23505')

    def test_reuse_after_delete_blocks_restore(self):
        sql=DELETE_ONE+"; INSERT INTO lifecycle.documents (tenant_id,doc_id,external_key,title) VALUES ('acme',3,'guide-v1','Replacement'); "+RESTORE_ONE
        self.rejected(scope(sql),'23505')

    def test_soft_delete_leaves_foreign_key_child(self):
        self.assertEqual(self.rows(scope(DELETE_ONE+"; SELECT count(*) FROM lifecycle.processing_jobs")), ['1'])

    def test_worker_must_check_active_parent(self):
        sql=DELETE_ONE+"; SELECT count(*) FROM lifecycle.processing_jobs j JOIN lifecycle.documents d USING (tenant_id,doc_id); SELECT count(*) FROM lifecycle.processing_jobs j JOIN lifecycle.active_documents d USING (tenant_id,doc_id)"
        self.assertEqual(self.rows(scope(sql)), ['1','0'])

    def test_event_has_before_and_after_title(self):
        sql="UPDATE lifecycle.documents SET title='Revised' WHERE doc_id=1; SELECT old_row->>'title',new_row->>'title',actor_id,db_user FROM lifecycle.document_events WHERE action='updated'"
        self.assertEqual(self.rows(scope(sql)), ['Guide|Revised|alice|doc_app'])

    def test_rollback_removes_state_and_audit_change(self):
        sql="BEGIN; SET LOCAL app.tenant_id='acme'; SET LOCAL app.actor_id='alice'; "+DELETE_ONE+"; ROLLBACK; "+scope("SELECT title FROM lifecycle.active_documents ORDER BY doc_id; SELECT count(*) FROM lifecycle.document_events")
        self.assertEqual(self.rows(sql), ['Guide','Draft','2'])

    def test_actor_required(self):
        self.rejected("BEGIN; SET LOCAL app.tenant_id='acme'; "+DELETE_ONE+'; ROLLBACK;','22023')

    def test_runtime_cannot_supply_creation_metadata(self):
        self.rejected(scope("UPDATE lifecycle.documents SET created_by='forged' WHERE doc_id=1"),'42501')

    def test_runtime_cannot_rewrite_events(self):
        self.rejected(scope("UPDATE lifecycle.document_events SET actor_id='forged'"),'42501')

    def test_audit_reads_remain_tenant_scoped(self):
        self.assertEqual(self.rows(scope('SELECT tenant_id,doc_id FROM lifecycle.document_events ORDER BY doc_id')), ['acme|1','acme|2'])

    def test_runtime_cannot_physically_delete(self):
        self.rejected(scope('DELETE FROM lifecycle.documents WHERE doc_id=1'),'42501')

    def test_purger_cannot_target_active_rows(self):
        sql="WITH removed AS (DELETE FROM lifecycle.documents RETURNING 1) SELECT count(*) FROM removed"
        self.assertEqual(self.rows(scope(sql),'doc_purger'), ['0'])

    def test_purge_retains_event_for_absent_document(self):
        sql="BEGIN; SET LOCAL app.tenant_id='acme'; SET LOCAL app.actor_id='alice'; SET LOCAL ROLE doc_app; UPDATE lifecycle.documents SET deleted_at=statement_timestamp() WHERE doc_id=2; SET LOCAL ROLE doc_purger; DELETE FROM lifecycle.documents WHERE doc_id=2 RETURNING doc_id; RESET ROLE; SELECT action FROM lifecycle.document_events WHERE doc_id=2 AND action='purged'; SELECT count(*) FROM lifecycle.documents WHERE tenant_id='acme' AND doc_id=2; ROLLBACK;"
        self.assertEqual(self.rows(sql,'postgres'), ['2','purged','0'])

    def test_referenced_tombstone_cannot_be_purged(self):
        sql="BEGIN; SET LOCAL app.tenant_id='acme'; SET LOCAL app.actor_id='alice'; SET LOCAL ROLE doc_app; "+DELETE_ONE+"; SET LOCAL ROLE doc_purger; DELETE FROM lifecycle.documents WHERE doc_id=1; ROLLBACK;"
        self.rejected(sql,'23001','postgres')
        self.assertEqual(self.rows(scope("SELECT count(*) FROM lifecycle.document_events WHERE action='purged'")), ['0'])

    def test_noop_update_is_still_an_audited_update(self):
        self.assertEqual(self.rows(scope("UPDATE lifecycle.documents SET title=title WHERE doc_id=1; SELECT count(*) FROM lifecycle.document_events WHERE action='updated'")), ['1'])

    def test_editing_tombstone_preserves_deletion_actor(self):
        sql=DELETE_ONE+"; SET LOCAL app.actor_id='bob'; UPDATE lifecycle.documents SET title='Correction' WHERE doc_id=1; SELECT deleted_by,updated_by FROM lifecycle.documents WHERE doc_id=1"
        self.assertEqual(self.rows(scope(sql)), ['alice|bob'])


if __name__=='__main__':
    unittest.main()
```

All 20 tests passed on PostgreSQL 18.1 with CPython 3.13.11. The complete demo and standalone SQL examples were checked against the fixture; the guided trigger branch was checked against its complete function rather than presented as standalone SQL. The tests cover local transitions, tenant-scoped reads, metadata, history, privilege failures, restoration conflicts, and reference-protected purge. They do not establish production migration safety, concurrency behavior, external deletion, independent audit durability, or compliance with any retention requirement.

Stop the disposable database after checking the examples:

```bash
docker stop sde-deletion-lesson-325
```

Startup's --rm removes the container when it stops, and its temporary database storage is discarded. The verification container for this draft was stopped after the checks.

## 3.2.5.11 Closing thought

A deletion marker changes which facts the service treats as current; it does not make retained facts cease to exist. Design restoration, history, and eventual removal together, so the promise made by a Delete button matches the work the system actually performs.

## Sources

- PostgreSQL 18, [Partial Indexes](https://www.postgresql.org/docs/18/indexes-partial.html) and [Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html). Support active-only unique indexes, default NULL treatment in uniqueness, composite foreign keys, and physical-delete reference actions. The fixture's restore and name-reuse outcomes were executed.
- PostgreSQL 18, [Trigger Functions](https://www.postgresql.org/docs/18/plpgsql-trigger.html), [Overview of Trigger Behavior](https://www.postgresql.org/docs/18/trigger-definition.html), and [CREATE FUNCTION](https://www.postgresql.org/docs/18/sql-createfunction.html). Support NEW/OLD/TG_OP, row-level BEFORE and AFTER execution, transaction participation, and the privilege/search-path requirements of SECURITY DEFINER functions.
- PostgreSQL 18, [Date/Time Types](https://www.postgresql.org/docs/18/datatype-datetime.html), [Date/Time Functions and Operators](https://www.postgresql.org/docs/18/functions-datetime.html), and [Sequence Manipulation Functions](https://www.postgresql.org/docs/18/functions-sequence.html). Support timestamptz rendering, transaction versus statement timestamps, and why allocated identifiers need not be gap-free after rollback.
- PostgreSQL 18, [JSON Functions and Operators](https://www.postgresql.org/docs/18/functions-json.html), [Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html), and [CREATE VIEW](https://www.postgresql.org/docs/18/sql-createview.html). Support row-to-JSON snapshots, tenant read policies and owner behavior, and the invoker view used for active reads.
- PostgreSQL 18, [Transaction Isolation](https://www.postgresql.org/docs/18/transaction-iso.html) and [PostgreSQL Error Codes](https://www.postgresql.org/docs/18/errcodes-appendix.html). Support the need to reason about concurrent row changes separately from sequential examples and the SQLSTATE conditions checked by the tests. No concurrent race experiment is claimed.
- PostgreSQL 18, [psql](https://www.postgresql.org/docs/18/app-psql.html), and the PostgreSQL Docker community's [PostgreSQL Docker Official Image documentation](https://github.com/docker-library/docs/blob/master/postgres/README.md). Support script execution and output flags, error stopping, image initialization, the local trust-authentication fixture, and the PostgreSQL 18 data-directory mount. The actual locally executed server was PostgreSQL 18.1.

Verified on: 2026-12-11
