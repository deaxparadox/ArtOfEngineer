<a id="topic-8-2-4"></a>
# 8.2.4 Vector stores: pgvector vs Pinecone and SQL vs NoSQL vector databases

Guide's highest vector score belongs to another tenant's Saturday manual. The stale Site A revision scores just as highly. The answer needs the active Site A rule from Acme. A store that accepts a vector and returns nearby IDs is useful only if Guide can put the correct limits on that search and verify what came back.

## 8.2.4.1 Keep search tied to the source of truth

A **vector store** holds embeddings and supports similarity queries, typically with record IDs and metadata filters. Guide also has authoritative records for source revisions and access. It can put embeddings in the same relational database or maintain a search projection in a separate service. A **projection** is a representation derived from source state for a particular read path. Compare the choices by what must be kept synchronized and by how the search behaves under the filters in real queries.

With PostgreSQL and the `pgvector` extension, Guide can store a vector on a relational row and combine a similarity operator with `WHERE` clauses or joins against current sources and principals. Use a database role and policies appropriate to the app. **Row-level security** (RLS) limits visible rows according to configured policies. Table owners normally bypass it unless configured otherwise, and superusers and roles with `BYPASSRLS` bypass it. Rehearse with the actual application role. A fixture under an admin role with literal predicates demonstrates the query, not production caller isolation. Also confirm your read path's consistency. A transaction on the primary can update a document and its vector in a single visible change. An asynchronous embed job or lagging read replica changes when a query sees that update.

Pinecone exposes managed vector indexes and record operations. A **namespace** scopes operations to a named subset of records. Its serverless multitenancy guide describes mapping tenants to namespaces. In Guide the backend derives that mapping from the authenticated tenant, and metadata can narrow searches within that scope to the relevant site or document class. Treat a separate search service's copy as a projection. The Pinecone freshness documentation describes eventually consistent query visibility after writes. Keep a durable publication or reconciliation mechanism, versioned IDs, and an authoritative check before using sensitive results. Coordinate deletes and changes with the source's permission rules. A successful write acknowledgement proves the write boundary that produced it, and the serving read needs its own verification.

**SQL** is the query language used here to work with relational tables. **NoSQL** covers multiple nonrelational data models, including document databases. Those labels say little about vector-search recall or update visibility. A document database can offer a vector index over document fields and filtered queries, as MongoDB Vector Search illustrates. Check its separate index build and consistency behavior along with its usual document operations. A managed vector service, a relational extension, and a document database can all find nearby vectors. Their integration points and operating responsibilities differ.

| Choice | How Guide would query | Evidence to gather before choosing |
| --- | --- | --- |
| PostgreSQL with pgvector | Join or filter source rows, order eligible rows by vector distance | Query plans, filtered recall and tail latency, effect on the primary or replicas, actual app-role permissions |
| Pinecone serverless | Search the trusted tenant namespace with applicable metadata filters | Write-to-query visibility, namespace behavior, filtered recall, request limits, cost and network latency |
| Document store with vector search | Search a vector index associated with documents and supported indexed filters | Query restrictions, update visibility, schema and index migration, and search resource isolation |

## 8.2.4.2 Run an exact filtered pgvector query

In the PostgreSQL fixture the query vector is `[1,0,0]`. Both `W8` and `OTHER-W9` match that vector exactly. Both must be excluded. `W8` is superseded and the other record belongs to a different tenant. After `WHERE` narrows the eligible rows, `<=>` computes **cosine distance**, equal to one minus cosine similarity. Order by increasing distance to bring the nearest rows first. The `id` tie-breaker makes this exact fixture's output predictable when distances tie.

```sql
SELECT id, embedding <=> '[1,0,0]'::vector AS distance
FROM passage
WHERE tenant = 'acme' AND site = 'site-a' AND active
ORDER BY embedding <=> '[1,0,0]'::vector, id
LIMIT 2;
```

Use a disposable PostgreSQL 18 database with pgvector 0.8.7 available. The following commands use an already downloaded image in a container with no network attachment and remove the container after the run. The SQL creates its test objects inside a transaction and rolls back. It checks the ordered IDs as well as printing rounded similarities.

```sh
(
  set -eu
  guide_pg=$(docker run --pull never --rm --network none -d \
    -e POSTGRES_PASSWORD=guide-lab pgvector/pgvector:0.8.7-pg18-trixie)
  trap 'docker stop "$guide_pg" >/dev/null' EXIT
  for attempt in $(seq 1 30); do
    if docker exec "$guide_pg" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then
      break
    fi
    sleep 1
  done
  docker exec -i "$guide_pg" psql -X -v ON_ERROR_STOP=1 -U postgres \
    < code/8.2.4/rank_policy.sql
)
```

Runnable file [rank_policy.sql](code/8.2.4/rank_policy.sql).

```sql file=rank_policy.sql
BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TEMP TABLE passage (
    id text PRIMARY KEY,
    tenant text NOT NULL,
    site text NOT NULL,
    active boolean NOT NULL,
    embedding vector(3) NOT NULL
);

INSERT INTO passage (id, tenant, site, active, embedding) VALUES
    ('C42', 'acme', 'site-a', true, '[0.6,0.8,0]'),
    ('W9', 'acme', 'site-a', true, '[0.8,0.6,0]'),
    ('W8', 'acme', 'site-a', false, '[1,0,0]'),
    ('OTHER-W9', 'other', 'site-a', true, '[1,0,0]');

CREATE TEMP VIEW guide_ranked AS
SELECT id, embedding <=> '[1,0,0]'::vector AS distance
FROM passage
WHERE tenant = 'acme' AND site = 'site-a' AND active
ORDER BY embedding <=> '[1,0,0]'::vector, id
LIMIT 2;

SELECT id, round((1 - distance)::numeric, 3) AS cosine_similarity
FROM guide_ranked
ORDER BY distance, id;

DO $$
DECLARE
    actual text[];
BEGIN
    SELECT array_agg(id ORDER BY distance, id) INTO actual FROM guide_ranked;
    IF actual IS DISTINCT FROM ARRAY['W9', 'C42']::text[] THEN
        RAISE EXCEPTION 'unexpected result: %', actual;
    END IF;
END;
$$;

ROLLBACK;
```

The executed result was `W9` at `0.800`, then `C42` at `0.600`. The fourth record's perfect cosine and the archived revision's perfect cosine had no effect on the returned rows. The fixture deliberately uses exact search and tiny vectors. It verifies filtering and ordering on this PostgreSQL version. It supplies no performance or recall measurement for a production index or comparison with Pinecone.

## 8.2.4.3 Try it when an approximate index returns too few rows

Guide adds an **approximate nearest-neighbor index**, which explores part of the search space to return likely neighbors faster. A selective permission filter now leaves only two results even though ten qualifying rows exist. What should you check before changing the model?

**Worked answer.** Run the exact query with the same filter as a reference and inspect the approximate query plan. In pgvector 0.8.7, filtering with approximate indexes can remove candidates after the index scans them. Iterative scans or a larger search budget can look for additional qualifying rows, and targeted partitioning or an exact search over a small eligible slice can be worth testing. Measure recall against the exact baseline and check latency under realistic filter selectivity. Even a perfectly executed vector search may miss an exact policy identifier when that identifier is the strongest clue, which is why Guide also keeps a lexical path.

## Sources

- Documents distance operators, exact and approximate search, filtering, and iterative scans. [pgvector v0.8.7](https://github.com/pgvector/pgvector/blob/v0.8.7/README.md)
- Describes row filtering and which execution roles bypass it. [PostgreSQL 18, Row Security Policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html)
- Describes namespaces and write-to-query visibility for the documented deployment. [Pinecone multitenancy](https://docs.pinecone.io/guides/data/implement-multitenancy), [Pinecone data freshness](https://docs.pinecone.io/guides/data/check-data-freshness)
- Illustrates document fields, vector indexes, and indexed metadata filtering. [MongoDB Vector Search Overview](https://www.mongodb.com/docs/vector-search/)

Verified on: 2026-12-28
