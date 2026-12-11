<a id="topic-3-2-4"></a>

# 3.2.4 Multi-tenancy: tenant_id, schema-per-tenant, and RLS

An acme support agent opens document 1 and sees Private, another customer's document. The database has not corrupted its keys: acme's Guide and other's Private both have tenant-local ID 1. A newly added query asked for doc_id 1 without carrying the customer boundary into the lookup.

The previous lesson prevented a membership from pointing across tenants. That did not prevent a reader from asking a broader question than intended. We now need to decide where the customer boundary is expressed, which component enforces it, and what happens when a connection is reused for another request.

**Scope:** [3.2.4 Multi-tenancy: tenant_id, schema-per-tenant, and row-level security](README.md#topic-3-2-4). We develop shared tables, composite identities, trusted tenant context, schema routing and privileges, PostgreSQL row-level security, transaction-scoped context, role bypasses, and operational consequences. The document service and its customers are hypothetical. Tenant separation does not by itself authorize every user within a tenant.

**Prerequisites:** [3.2.1 Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1), [3.2.3 Many-to-many relationships](QA-3.2.3-many-to-many-relationships.md#topic-3-2-3), and [3.1.3 Joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3). This lesson switches from SQLite to PostgreSQL because the policy behavior is PostgreSQL-specific. SQL was executed on PostgreSQL 18.1, and the standard-library test driver on CPython 3.13.11. Sources target PostgreSQL 18. No performance measurements or production incidents are claimed.

## 3.2.4.1 Follow the customer identity beyond the URL

A tenant is a customer or organizational boundary whose data must be handled under its own access rules. Multi-tenancy means one service serves multiple such boundaries. Sharing a service does not determine whether its tables, schemas, databases, or machines must also be shared.

For acme's request, the meaningful document identity is `(acme,1)`. A server should first authenticate the caller, establish which tenants that caller may act within, and authorize the selected tenant and operation. Only then should it resolve the document. A tenant ID in a URL, header, or JSON body is an input to that decision, not proof of permission.

```text
authenticated caller
        |
        v
authorize selected tenant and operation
        |
        v
trusted request context: tenant = acme
        |
        v
database operation on (acme, 1)
```

The arrows represent decisions, not a claim that placing a value in an object makes it trustworthy. An application that accepts other's ID from an unauthorized acme caller has already chosen the wrong boundary before any SQL runs.

That context must accompany work performed later. If document processing moves to a queue, a worker needs an authorized job identity and tenant context; the original web request's memory does not travel with it. A cache keyed only by doc_id can return Private for Guide even when the database query is perfect. The same identity reasoning applies to object-storage keys and document-search filters. We will test the database boundary here, not those external systems.

## 3.2.4.2 Start with shared tables and discover what keys cannot do

Our shared table contains `(acme,1,Guide)`, `(acme,2,Draft)`, `(other,1,Private)`, and `(other,77,Hidden)`. Its primary key is `(tenant_id,doc_id)`. Collections and their document memberships use the tenant-scoped keys derived in 3.2.3.

A correctly scoped lookup, written with a fixed fixture value here, is:

```sql
SELECT doc_id, title FROM shared.documents
WHERE tenant_id='acme' AND doc_id=1;
```

In the completed fixture, execute this inside the acme transaction developed below; it returns Guide. Application SQL should bind the authorized values rather than build SQL text from input. The literal is readable teaching data, not a reason to interpolate request strings.

With shared tables, every relevant read and write must carry the scope. A join needs full tenant-scoped identities on both sides. A count, export, background repair, or alternate endpoint is still a read path; restricting the main detail endpoint does not constrain it automatically.

Primary and foreign keys answer a different question. The composite key permits acme/1 and other/1 to coexist. The composite membership references reject acme's attempt to reference document 77, which exists only under other. Those constraints do not decide which valid rows a caller may read.

Shared tables make one logical table definition serve all customers. That simplifies a change to the document shape, but concentrates the consequences of a missing scope and shares storage and execution resources. A large customer's expensive scan can consume resources used by smaller customers. This resource contention is often called a noisy-neighbor problem; access isolation and resource isolation are separate requirements.

## 3.2.4.3 Move Guide into a schema and ask what actually changed

A PostgreSQL schema is a named namespace inside a database. Schema-per-tenant gives acme a table such as tenant_acme.documents and other a table such as tenant_other.documents. Each table can use a local primary key doc_id because its table location already contributes the tenant identity.

The fixture includes both schema tables so we can examine this alternative without migrating the shared tables. A role is a named database identity with privileges. LOGIN allows it to connect initially; a NOLOGIN role can instead own objects or group privileges. Our schema_acme_app role receives schema USAGE and table SELECT only for tenant_acme. USAGE permits resolving objects in the schema; it does not itself grant permission to read every table there.

Under that role, a qualified read from tenant_acme.documents succeeds. A qualified read from tenant_other.documents fails with a permission error. The meaningful boundary is the grant structure and the chosen role, not the fact that two names look separate.

Now give a routing role access to both schemas. search_path is PostgreSQL's ordered list of schemas used to resolve an unqualified name such as documents. This transaction selects acme's table by default:

```sql
BEGIN;
SET LOCAL search_path = tenant_acme, pg_catalog;
SELECT title FROM documents ORDER BY doc_id;
SELECT title FROM tenant_other.documents;
ROLLBACK;
```

Run as schema_router. The first SELECT returns Guide and Draft; the second still returns Private. A search path selects where an unqualified name is found. It does not revoke existing privileges to explicitly named objects elsewhere.

Routing therefore still needs a trusted mapping from authorized tenant to schema and an appropriate role model. Schema names are SQL identifiers, not ordinary bound values. Resolve them from a controlled tenant registry and use the driver's identifier-composition API when constructing qualified SQL; a value placeholder is not an identifier-quoting mechanism. The executable example uses fixed schema names and does not implement a dynamic router.

Also control who can create objects in schemas on the search path. Otherwise a similarly named object can redirect an unqualified reference. Our runtime roles cannot create objects in these schemas, and the setup explicitly removes public-schema CREATE from PUBLIC, PostgreSQL's group representing all roles. Existing deployments require checking their actual grants rather than assuming defaults.

Separate schemas let a customer have its own table objects, but a migration now has multiple objects to update and possibly several versions in flight. Tracking provisioning, migration progress, tenant-specific exports, and deletion becomes operational work. Schemas still share a database and server resources. A schema is neither a separate process nor a promise of independent backup recovery.

## 3.2.4.4 Put a second read boundary around shared rows

The team likes shared tables, but does not want every new query to be able to forget the boundary silently. PostgreSQL row-level security, abbreviated RLS, adds policies controlling which rows a database role may read or modify through ordinary table operations. It complements shared tenant_id columns; it is not a competing table layout.

Ordinary privileges must first allow the operation. RLS then narrows the eligible rows for a role subject to it. Enabling RLS without an applicable policy denies ordinary row access. Creating a policy without enabling RLS does not activate that restriction.

The following guided fragment is part of the complete setup, run by the table owner. We use one policy for all ordinary row commands:

```sql
ALTER TABLE shared.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared.documents FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON shared.documents TO tenant_app
    USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''));
```

Follow the expression before relying on it. current_setting reads a connection setting; its true argument requests NULL instead of an error if the name is missing. NULLIF(value,'') also converts an empty string to NULL. The tenant_id comparison must evaluate to true to admit a row. With no meaningful context it is unknown rather than true, so the row is not admitted.

During an acme transaction, acme/1 and acme/2 satisfy the expression; other/1 and other/77 do not. A SELECT without a tenant WHERE clause therefore sees Guide and Draft under tenant_app. A missing filter is still a code defect, but the policy prevents this particular defect from broadening the result across tenants.

USING governs existing-row visibility for reads and which existing rows can be targeted for modification. WITH CHECK governs proposed rows for insertion or update. They protect different moments. Under acme context, inserting an other row fails. Changing visible Draft into an other row also fails. Trying to update an already hidden other row instead finds no eligible row; the fixture reports zero affected rows rather than an authorization error.

The same policy must cover collections and memberships, not only documents. The complete setup protects all three. A join omitting its tenant comparison happens to remain tenant-contained in the narrow test because both tables are filtered to acme. Keep the complete join anyway: identity rules remain necessary for privileged queries and for future policy changes. RLS does not redefine the join's meaning.

Nor does it replace foreign keys. An acme membership row passes its own tenant policy but still cannot reference acme/77 when that document does not exist. The policy establishes row scope; the composite foreign key establishes the relationship's validity.

## 3.2.4.5 Make tenant context live exactly as long as the work

A service commonly reuses database connections through a pool: a component that lends an existing connection to one request and later to another. A connection retains session state. Setting acme once and returning that connection without cleanup can let a later request inherit acme.

Our example gives context a transaction lifetime. BEGIN starts a transaction, SET LOCAL changes the setting only within it, and COMMIT or ROLLBACK ends that local setting. Save this complete example as request.sql and run it as tenant_app after setup:

```sql file=request.sql
BEGIN;
SET LOCAL app.tenant_id = 'acme';
SELECT doc_id, title FROM shared.documents ORDER BY doc_id;
COMMIT;
BEGIN;
SELECT count(*) FROM shared.documents;
ROLLBACK;
```

The first SELECT returns `1|Guide` and `2|Draft` in psql's unaligned output. The next transaction returns count 0 because it has no meaningful tenant context. The tests also exercise rollback and observe the same reset. Within each test of reuse, both transactions run in one psql session, so a new connection cannot hide leftover state.

Contrast ordinary SET, whose successful session-level change survives a commit. The test sets acme with SET, commits one transaction, then begins another without setting context; the second transaction still sees two acme rows. That is the leak a pool can carry to a new borrower.

There is another subtlety: SET LOCAL restores the previous session baseline at transaction end. If an earlier bug set the session baseline to other, locally setting acme does not remove that baseline. The tests observe Guide and Draft inside the local transaction, then Private and Hidden afterward. A default-deny expectation therefore requires a clean session baseline as well as correct use of local settings. Initialize and reset pooled state according to the driver's and pool's contracts, roll back failed work, and never mix this pattern with persistent tenant settings.

Every transaction performing tenant work must establish context before its first relevant query. If one request uses two transactions, it must establish context twice. In autocommit mode, setting a transaction-local value in one statement and querying in the next does not give both statements the same transaction lifetime. Keep context installation and tenant SQL in the same explicit transaction.

For an application driver, PostgreSQL's set_config function can take a bound tenant value; its third argument true requests transaction-local scope. That avoids interpolating a tenant string into SET syntax. This page uses fixed SQL fixtures rather than presenting an unexecuted driver-specific wrapper. Transaction-pooling middleware has its own borrowing contract; the test verifies PostgreSQL session behavior, not a particular pool product's reset implementation.

## 3.2.4.6 State who is trusted to choose the context

It is tempting to call the setting a tenant identity token. It is only a setting. PostgreSQL accepts custom configuration names containing a dot, and this ordinary application role can change app.tenant_id itself.

The test begins with acme context, issues another SET LOCAL selecting other, and successfully reads Private. The policy is operating exactly as written: it compares rows with the value the connection currently asserts. Nothing in that comparison proves the caller was entitled to choose that value.

This design trusts the service to authenticate and authorize the tenant, bind values safely, and prevent arbitrary SQL execution. It provides useful protection against omitted filters under the correct context. It does not confine an attacker who can issue arbitrary SQL as tenant_app, hold its credentials, or control the context-selection code.

If that stronger boundary is required, change the identity model. For example, a database role granted only acme's schema can be denied access to other's schema even if it tries a qualified name, as our schema_acme_app test shows. Alternatively, a policy can derive scope from a controlled mapping of database roles rather than an application-writable assertion. The role grants, credential routing, membership, and ability to SET ROLE then become part of the boundary. A shared service credential able to assume every tenant role still represents broad trust.

A privileged function can be another controlled entry point, but merely hiding SET inside a function does not authenticate its tenant argument. Its effective privileges, accessible tables, name resolution, and authorization checks need their own design. Select an enforcement model for the threat you need to contain; do not infer a stronger identity guarantee from a true comparison.

## 3.2.4.7 Test the role and the operations that can escape the policy

The complete fixture separates tenant_owner, a NOLOGIN object owner, from tenant_app, the ordinary LOGIN runtime role. tenant_app is neither a superuser nor marked BYPASSRLS, does not own the protected tables, and has no membership allowing it to assume their owner. The role receives only the required schema access and table SELECT, INSERT, UPDATE, and DELETE privileges.

Table owners normally bypass RLS. FORCE ROW LEVEL SECURITY makes the owner subject to row policies for ordinary access, but does not remove the owner's power to alter its table and policies. In the fixture, policies apply specifically to tenant_app, so the forced owner has no matching policy and sees zero rows. Temporarily removing FORCE lets the owner see all four document rows. Both observations are tested with changes rolled back afterward.

Superusers and roles with BYPASSRLS bypass policies even with FORCE. The superuser inspection sees all four rows. Successful tests made only as an administrator would therefore prove very little about tenant_app's view. Our row-access checks open real sessions as tenant_app; administrator sessions are confined to setup and deliberate bypass experiments.

Adding policies also requires care. Ordinary policies are permissive by default: applicable permissive policies combine with OR, so another policy allowing true can broaden access. A test adds that policy temporarily and observes all four rows. Restrictive policies can add AND conditions, but need an applicable permissive grant of row access as well. Inspect the combined policy set rather than reading a reassuring tenant policy in isolation.

RLS governs ordinary row operations, not every database command. TRUNCATE removes table contents without applying row policies; the runtime must not receive that privilege. REFERENCES and internal integrity checks also are not a row-policy filter. Our runtime's TRUNCATE attempt and attempt to disable RLS both fail because privileges are withheld. Setting row_security to off is not an ordinary role's escape hatch either; the test gets an error rather than unrestricted rows.

Constraint errors can reveal information about values even when the corresponding rows are not visible. Tenant-scoped business uniqueness and references avoid some inappropriate cross-tenant comparisons, but do not make the system free of inference channels. Application error handling should not disclose raw database details as proof of another customer's state. Constraints remain necessary; they just serve a different purpose from visibility policies.

Views and functions add another privilege path. PostgreSQL views normally use the view owner's underlying permissions and policies. The fixture explicitly creates shared.document_view with security_invoker=true, which makes the invoking user's permissions and policies apply to its base relations. The ordinary-role test sees only Guide and Draft. This is not a claim that every view or function automatically preserves a tenant boundary; review the effective identity on every exposed path.

## 3.2.4.8 Choose a boundary whose operating costs you can support

The original leak made shared rows feel unsafe. The experiments show why the choice needs more precision: table layout, trusted identity, row enforcement, and resource allocation are different decisions.

| Arrangement | Where a document lives | What carries the access boundary | Work exposed by growth |
| --- | --- | --- | --- |
| Shared tables, application scope | shared.documents with tenant_id | Authorized context and correctly scoped statements | Every query path needs scope; shared resource use |
| Shared tables plus RLS | The same tenant-keyed table | Grants, effective role, policies, and trusted context | Policy coverage, role tests, connection-state discipline |
| Schema per tenant | tenant_acme.documents | Schema/table privileges plus authorized routing | Provisioning and migrations across many table objects |
| Database per tenant | A tenant-specific database | Connection authorization and database privileges | More databases and connection routing to operate |

A separate database on the same server still shares server resources. A dedicated server can move that boundary again, with its own operating and cost consequences. No row policy in this example reserves CPU, storage bandwidth, or a latency budget for acme.

For our small document service, shared tables plus explicit tenant keys and tested RLS provide an understandable second check against a missing filter. That is a decision for this hypothetical scenario, not a universal recommendation. A customer's isolation, residency, customization, recovery, or threat requirements can justify a different layout. Verify that a proposed deployment actually supplies the required boundary instead of treating a schema or database name as sufficient evidence.

The design must survive changes. A new shared table needs keys, grants, policies, and tests under the runtime role. Copying data into an export table or a materialized read model does not automatically carry the original policy. A cross-tenant maintenance job should have an explicit, narrowly governed privileged path rather than borrowing a web runtime context accidentally. Tenant-specific recovery needs a rehearsed procedure; simply splitting namespaces does not demonstrate that it works.

Carry the same boundary into the GenAI path. A document-search request should identify eligible tenant data before any unauthorized content enters a prompt, returned snippet, or model-processing step. A tenant-qualified cache key and object reference should agree with that decision. Those systems need their own negative tests using colliding local IDs; this lesson's SQL tests do not establish their isolation.

## 3.2.4.9 Run the isolated PostgreSQL experiment

Save tenancy.sql and request.sql from this page, and the appendix test_tenancy.py, in one working directory. Setup is for an empty disposable database: it creates fixed role and schema names and is intentionally not rerunnable against an existing installation. The two schema-per-tenant tables are separate comparison fixtures, not additional live authorities for shared.documents.

The following command starts an isolated PostgreSQL 18 container with temporary database storage. It publishes no ports and has no container network. Trust authentication is used only for this local disposable fixture; these are not deployment authentication instructions. The postgres:18 tag used here resolved to PostgreSQL 18.1 when executed; a mutable tag can resolve differently later, so record SELECT version() when reproducing the experiment.

```bash
# Run only if this disposable container name is unused.
docker run --rm -d --network none \
  --name sde-tenancy-lesson-324 \
  --tmpfs /var/lib/postgresql \
  -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker exec sde-tenancy-lesson-324 pg_isready -U postgres
```

Wait for pg_isready to report accepting connections before loading the schema; repeat the readiness check if initialization is still running. Docker must be available to your user. No local PostgreSQL service or Python database package is required because the fixture uses psql inside the container.

The complete SQL setup follows the reasoning already developed: distinct owner and runtime roles, complete identities, matching grants, policies on every operational tenant table, then comparison schemas with deliberately different privileges. The owner is granted database CREATE solely to provision the schemas; the runtime is not. SET ROLE changes the effective role for setup and RESET ROLE restores the administrator. All setup changes are enclosed in a transaction.

```sql file=tenancy.sql
BEGIN;
CREATE ROLE tenant_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
CREATE ROLE tenant_app LOGIN NOSUPERUSER NOBYPASSRLS;
CREATE ROLE schema_acme_app LOGIN NOSUPERUSER NOBYPASSRLS;
CREATE ROLE schema_router LOGIN NOSUPERUSER NOBYPASSRLS;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

GRANT CREATE ON DATABASE postgres TO tenant_owner;
SET ROLE tenant_owner;
CREATE SCHEMA shared AUTHORIZATION tenant_owner;
CREATE TABLE shared.documents (
    tenant_id text NOT NULL,
    doc_id integer NOT NULL,
    title text NOT NULL,
    PRIMARY KEY (tenant_id, doc_id)
);
CREATE TABLE shared.collections (
    tenant_id text NOT NULL,
    collection_id integer NOT NULL,
    name text NOT NULL,
    PRIMARY KEY (tenant_id, collection_id)
);
CREATE TABLE shared.collection_documents (
    tenant_id text NOT NULL,
    collection_id integer NOT NULL,
    doc_id integer NOT NULL,
    PRIMARY KEY (tenant_id, collection_id, doc_id),
    FOREIGN KEY (tenant_id, collection_id)
        REFERENCES shared.collections (tenant_id, collection_id)
        ON DELETE CASCADE,
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES shared.documents (tenant_id, doc_id)
        ON DELETE CASCADE
);
CREATE INDEX memberships_by_document
    ON shared.collection_documents (tenant_id, doc_id, collection_id);
INSERT INTO shared.documents VALUES
    ('acme',1,'Guide'), ('acme',2,'Draft'),
    ('other',1,'Private'), ('other',77,'Hidden');
INSERT INTO shared.collections VALUES
    ('acme',10,'Onboarding'), ('other',10,'Private set');
INSERT INTO shared.collection_documents VALUES
    ('acme',10,1), ('acme',10,2), ('other',10,1);

ALTER TABLE shared.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared.documents FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON shared.documents TO tenant_app
    USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''));
ALTER TABLE shared.collections ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared.collections FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON shared.collections TO tenant_app
    USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''));
ALTER TABLE shared.collection_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared.collection_documents FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON shared.collection_documents TO tenant_app
    USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), ''));
GRANT USAGE ON SCHEMA shared TO tenant_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON shared.documents,
    shared.collections, shared.collection_documents TO tenant_app;

CREATE TABLE shared.deny_demo (id integer PRIMARY KEY);
INSERT INTO shared.deny_demo VALUES (1);
ALTER TABLE shared.deny_demo ENABLE ROW LEVEL SECURITY;
GRANT SELECT ON shared.deny_demo TO tenant_app;
CREATE VIEW shared.document_view WITH (security_invoker=true)
    AS SELECT tenant_id, doc_id, title FROM shared.documents;
GRANT SELECT ON shared.document_view TO tenant_app;

CREATE SCHEMA tenant_acme AUTHORIZATION tenant_owner;
CREATE SCHEMA tenant_other AUTHORIZATION tenant_owner;
CREATE TABLE tenant_acme.documents (doc_id integer PRIMARY KEY, title text NOT NULL);
CREATE TABLE tenant_other.documents (doc_id integer PRIMARY KEY, title text NOT NULL);
INSERT INTO tenant_acme.documents VALUES (1,'Guide'), (2,'Draft');
INSERT INTO tenant_other.documents VALUES (1,'Private');
GRANT USAGE ON SCHEMA tenant_acme TO schema_acme_app, schema_router;
GRANT SELECT ON tenant_acme.documents TO schema_acme_app, schema_router;
GRANT USAGE ON SCHEMA tenant_other TO schema_router;
GRANT SELECT ON tenant_other.documents TO schema_router;
RESET ROLE;
COMMIT;
```

Load the setup as the administrator, then run the request as the ordinary application role:

```bash
docker exec -i sde-tenancy-lesson-324 \
  psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres < tenancy.sql
docker exec -i sde-tenancy-lesson-324 \
  psql -X -qAt -v ON_ERROR_STOP=1 -U tenant_app -d postgres < request.sql
```

Here -X ignores psql startup customization, -q suppresses routine command messages, -A requests unaligned columns, and -t removes headings and row-count footers. ON_ERROR_STOP makes a SQL failure stop the script rather than continuing through broken setup. The shell redirects each local file to the container process's standard input; no repository directory is mounted into the container.

Observed request output:

```text
1|Guide
2|Draft
0
```

The setup omits a tenant registry and user-membership tables to isolate policy behavior. An application would still need those authorization and provisioning decisions, secure credentials, and connection lifecycle handling. The comparison fixtures do not constitute a deployable tenant-routing service.

## 3.2.4.10 Try changing who controls the boundary

**Exercise 1.** An acme request arrives with other in a user-supplied tenant header. The server copies it into app.tenant_id and runs an unfiltered query. Which rows can the policy return, and where must the correction happen?

**Solution.** It can return other's rows because the setting now asserts other. The server must authenticate the caller and authorize the selected tenant before installing context. Parameter binding prevents a value from becoming SQL syntax, but does not make an unauthorized tenant choice legitimate. If untrusted clients can issue arbitrary database SQL under the shared role, the custom-setting design does not supply the required boundary at all.

**Exercise 2.** A pooled connection has a persistent other setting. A request locally sets acme, reads Guide, and commits. What would an unscoped query in the next transaction see? Does adding FORCE ROW LEVEL SECURITY fix the problem?

**Solution.** The local setting ends and the previous other baseline returns, so the next transaction can see Private and Hidden. FORCE changes the table owner's policy participation, not the provenance or cleanup of the tenant setting. Keep a clean session baseline, install authorized context in every work transaction, and test connection reuse under the pool actually deployed.

**Exercise 3.** A schema-per-tenant service grants one runtime role access to every tenant schema, then selects the tenant by search_path. A reviewer claims the schemas prevent cross-tenant reads. Construct the counterexample and identify a stronger grant model.

**Solution.** With tenant_acme on the path, explicitly select tenant_other.documents. The broad role still has permission, as the schema_router experiment demonstrates. A role restricted to tenant_acme can instead be denied access to tenant_other; mapping a request to that restricted role must itself be authorized. Separate namespaces help organization and routing, but the role's privileges define the access it can exercise.

**Exercise 4.** A new policy allows support staff to read all rows and applies to the same runtime role as the tenant policy. Both are permissive. Does the tenant policy still restrict the result? How should cross-tenant support access be approached?

**Solution.** The policies combine with OR, so the broad allowance can admit rows rejected by the tenant predicate. Keep ordinary tenant work under a role whose combined policies preserve its boundary. Give intentional support work a separate, explicitly authorized and auditable privilege path appropriate to the product's requirements. Merely adding a restrictive policy is not a substitute for understanding which roles and commands every policy applies to.

**Exercise 5.** A developer protects documents with RLS but stores generated summaries in an unprotected table keyed only by doc_id. Why is a passing document-read test insufficient? Propose an independent negative test.

**Solution.** Summaries are a separate read path, and doc_id 1 is ambiguous across customers. Give the derived data tenant-qualified identity and an appropriate access boundary. Store distinct summaries for acme/1 and other/1, then attempt to read other's summary through the acme path, including a cache hit and a background-worker path if they exist. Database document tests do not establish properties of those components. These proposed integration tests are exercises; they were not executed in this fixture.

## 3.2.4.11 Appendix: reproduce the role and reuse tests

Save the following file as test_tenancy.py. It uses only Python's standard library and the running disposable container. run_sql starts psql with an argument list rather than a shell command, passes SQL through standard input, captures its output, and limits each invocation to twenty seconds. Most tests connect as tenant_app; the explicit administrative experiments identify their postgres role argument.

scoped wraps fixed fixture SQL in a transaction ending with ROLLBACK. Its two-value fixture allowlist is not application authorization. rows requires successful execution before comparing returned lines. rejected requires failure and checks a SQLSTATE, PostgreSQL's five-character error code: 42501 means insufficient privilege, including these row-policy denials, and 23503 means a foreign-key violation. The reuse tests deliberately put successive transactions in one invocation to retain the same session.

```bash
python3.13 test_tenancy.py -q
```

```python file=test_tenancy.py
import os
import subprocess
import unittest

CONTAINER = os.environ.get('SDE_TENANCY_CONTAINER', 'sde-tenancy-lesson-324')


def run_sql(sql, role='tenant_app'):
    return subprocess.run(
        ['docker', 'exec', '-i', CONTAINER, 'psql', '-X', '-qAt',
         '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose',
         '-U', role, '-d', 'postgres'],
        input=sql, text=True, capture_output=True, timeout=20)


def scoped(sql, tenant='acme'):
    # These are two fixed fixtures, not an application authorization layer.
    if tenant not in ('acme', 'other'):
        raise ValueError('unknown fixture tenant')
    return f"BEGIN; SET LOCAL app.tenant_id='{tenant}'; {sql}; ROLLBACK;"


class TenantTests(unittest.TestCase):
    def rows(self, sql, role='tenant_app'):
        result = run_sql(sql, role)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def rejected(self, sql, state, role='tenant_app'):
        result = run_sql(sql, role)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(state, result.stderr)

    def test_missing_context_sees_zero(self):
        self.assertEqual(self.rows('SELECT count(*) FROM shared.documents'), ['0'])

    def test_acme_unfiltered_read(self):
        self.assertEqual(self.rows(scoped('SELECT doc_id,title FROM shared.documents ORDER BY doc_id')),
                         ['1|Guide', '2|Draft'])

    def test_other_unfiltered_read(self):
        self.assertEqual(self.rows(scoped('SELECT doc_id,title FROM shared.documents ORDER BY doc_id', 'other')),
                         ['1|Private', '77|Hidden'])

    def test_policies_cover_both_sides_of_bad_join(self):
        self.assertEqual(self.rows(scoped('''SELECT d.title
            FROM shared.collection_documents AS m
            JOIN shared.documents AS d ON d.doc_id=m.doc_id
            WHERE m.collection_id=10 ORDER BY d.doc_id''')), ['Guide','Draft'])

    def test_cross_tenant_insert_rejected(self):
        self.rejected(scoped("INSERT INTO shared.documents VALUES ('other',99,'Wrong')"), '42501')

    def test_cross_tenant_update_rejected(self):
        self.rejected(scoped("UPDATE shared.documents SET tenant_id='other',doc_id=99 WHERE doc_id=2"), '42501')

    def test_hidden_update_affects_no_rows(self):
        self.assertEqual(self.rows(scoped("WITH changed AS (UPDATE shared.documents SET title='Wrong' WHERE tenant_id='other' RETURNING 1) SELECT count(*) FROM changed")), ['0'])

    def test_hidden_delete_affects_no_rows(self):
        self.assertEqual(self.rows(scoped("WITH changed AS (DELETE FROM shared.documents WHERE tenant_id='other' RETURNING 1) SELECT count(*) FROM changed")), ['0'])

    def test_own_write_and_tenant_local_identity(self):
        self.assertEqual(self.rows(scoped("INSERT INTO shared.documents VALUES ('acme',77,'Own'); SELECT title FROM shared.documents WHERE doc_id=77")), ['Own'])

    def test_composite_reference_still_required(self):
        self.rejected(scoped("INSERT INTO shared.collection_documents VALUES ('acme',10,77)"), '23503')

    def test_default_deny_without_policy(self):
        self.assertEqual(self.rows(scoped('SELECT count(*) FROM shared.deny_demo')), ['0'])

    def test_transaction_local_context_clears_after_commit(self):
        self.assertEqual(self.rows("BEGIN; SET LOCAL app.tenant_id='acme'; SELECT count(*) FROM shared.documents; COMMIT; BEGIN; SELECT count(*) FROM shared.documents; ROLLBACK;"), ['2','0'])

    def test_transaction_local_context_clears_after_rollback(self):
        self.assertEqual(self.rows("BEGIN; SET LOCAL app.tenant_id='acme'; SELECT count(*) FROM shared.documents; ROLLBACK; BEGIN; SELECT count(*) FROM shared.documents; ROLLBACK;"), ['2','0'])

    def test_session_setting_leaks_into_next_transaction(self):
        self.assertEqual(self.rows("SET app.tenant_id='acme'; BEGIN; SELECT count(*) FROM shared.documents; COMMIT; BEGIN; SELECT count(*) FROM shared.documents; ROLLBACK;"), ['2','2'])

    def test_local_setting_restores_preexisting_session_baseline(self):
        self.assertEqual(self.rows("SET app.tenant_id='other'; BEGIN; SET LOCAL app.tenant_id='acme'; SELECT string_agg(title,',' ORDER BY doc_id) FROM shared.documents; COMMIT; SELECT string_agg(title,',' ORDER BY doc_id) FROM shared.documents;"), ['Guide,Draft','Private,Hidden'])

    def test_shared_role_can_forge_custom_context(self):
        self.assertEqual(self.rows(scoped("SET LOCAL app.tenant_id='other'; SELECT title FROM shared.documents WHERE doc_id=1")), ['Private'])

    def test_superuser_bypasses_force(self):
        self.assertEqual(self.rows('SELECT count(*) FROM shared.documents','postgres'), ['4'])

    def test_force_applies_to_owner_without_matching_policy(self):
        self.assertEqual(self.rows('BEGIN; SET LOCAL ROLE tenant_owner; SELECT count(*) FROM shared.documents; ROLLBACK;','postgres'), ['0'])

    def test_owner_normally_bypasses_without_force(self):
        self.assertEqual(self.rows('BEGIN; ALTER TABLE shared.documents NO FORCE ROW LEVEL SECURITY; SET LOCAL ROLE tenant_owner; SELECT count(*) FROM shared.documents; ROLLBACK;','postgres'), ['4'])

    def test_extra_permissive_policy_broadens_access(self):
        self.assertEqual(self.rows('BEGIN; CREATE POLICY broad ON shared.documents TO tenant_app USING (true); SET LOCAL ROLE tenant_app; SELECT count(*) FROM shared.documents; ROLLBACK;','postgres'), ['4'])

    def test_runtime_cannot_truncate(self):
        self.rejected(scoped('TRUNCATE shared.documents CASCADE'), '42501')

    def test_runtime_cannot_disable_rls(self):
        self.rejected('ALTER TABLE shared.documents DISABLE ROW LEVEL SECURITY', '42501')

    def test_row_security_off_does_not_bypass(self):
        self.rejected(scoped('SET LOCAL row_security=off; SELECT count(*) FROM shared.documents'), '42501')

    def test_invoker_view_uses_runtime_policies(self):
        self.assertEqual(self.rows(scoped('SELECT title FROM shared.document_view ORDER BY doc_id')), ['Guide','Draft'])

    def test_schema_role_reads_own_schema(self):
        self.assertEqual(self.rows('SELECT title FROM tenant_acme.documents ORDER BY doc_id','schema_acme_app'), ['Guide','Draft'])

    def test_schema_role_cannot_read_other_schema(self):
        self.rejected('SELECT * FROM tenant_other.documents', '42501', 'schema_acme_app')

    def test_search_path_does_not_remove_existing_privileges(self):
        self.assertEqual(self.rows('BEGIN; SET LOCAL search_path=tenant_acme,pg_catalog; SELECT title FROM documents ORDER BY doc_id; SELECT title FROM tenant_other.documents; ROLLBACK;','schema_router'), ['Guide','Draft','Private'])


if __name__ == '__main__':
    unittest.main()
```

All 27 tests passed on PostgreSQL 18.1 with CPython 3.13.11. The two standalone SQL examples, the request script, and the policy fragment completed inside a rolled-back owner transaction were also checked against the fixture. Administrative experiments roll back their table and policy changes. The tests reproduce database role behavior and sequential reuse within a session; they do not exercise a production pool, load, tenant authentication, cache, vector store, object storage, or recovery procedure.

After the checks, remove the disposable container and its temporary database:

```bash
docker stop sde-tenancy-lesson-324
```

The --rm option from startup removes this container when it stops. The lesson's verification container was stopped after checking the examples.

## 3.2.4.12 Closing thought

A tenant boundary is only as strong as the identity trusted to choose it and the paths that enforce it. Keep that identity attached to the work, then test the ordinary role on the query that forgot to be careful.

## Sources

- PostgreSQL 18, [Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) and [CREATE POLICY](https://www.postgresql.org/docs/18/sql-createpolicy.html). Support policy activation, existing-row versus proposed-row checks, default deny, policy combination, and limitations of row-policy filtering.
- PostgreSQL 18, [Schemas](https://www.postgresql.org/docs/18/ddl-schemas.html), [Privileges](https://www.postgresql.org/docs/18/ddl-priv.html), and [GRANT](https://www.postgresql.org/docs/18/sql-grant.html). Support namespaces, search-path resolution and trust, schema USAGE versus object access, ownership, and distinct row-operation and TRUNCATE privileges.
- PostgreSQL 18, [Role Attributes](https://www.postgresql.org/docs/18/role-attributes.html) and [Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html). Support LOGIN/NOLOGIN, administrative role attributes, and composite uniqueness and references. Owner/FORCE and BYPASSRLS behavior is also specified in Row Security Policies and reproduced in the tests.
- PostgreSQL 18, [System Administration Functions](https://www.postgresql.org/docs/18/functions-admin.html), [SET](https://www.postgresql.org/docs/18/sql-set.html), and [Customized Options](https://www.postgresql.org/docs/18/runtime-config-custom.html). Support current_setting, set_config, transaction-local lifetime, restoration of the session baseline, and custom two-part setting names. The ability of the fixture role to switch its asserted tenant was executed explicitly.
- PostgreSQL 18, [CREATE VIEW](https://www.postgresql.org/docs/18/sql-createview.html) and [PostgreSQL Error Codes](https://www.postgresql.org/docs/18/errcodes-appendix.html). Support security_invoker view behavior, underlying policy identity, and the SQLSTATE codes checked by the driver.
- PostgreSQL 18, [psql](https://www.postgresql.org/docs/18/app-psql.html). Supports command-line output options, startup-file suppression, SQL error handling, and script execution used by the reference and tests.
- PostgreSQL Docker community, [PostgreSQL Docker Official Image documentation](https://github.com/docker-library/docs/blob/master/postgres/README.md). Supports image setup, POSTGRES_HOST_AUTH_METHOD, and the PostgreSQL 18 data-directory layout used for the disposable fixture. This page records the locally executed server version rather than assuming a mutable tag always resolves to that version.

Verified on: 2026-12-11
