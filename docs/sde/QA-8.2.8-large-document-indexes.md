<a id="topic-8-2-8"></a>
# 8.2.8 10M+ document indexes: partitioning, tiered and hierarchical indexes

Guide grows from a few site manuals to millions of documents across organizations. A typical request still concerns one site and the policy in effect on one date. If every request searches every part of the corpus, it waits for much more work than this answer requires. The index has to grow while keeping the evidence path precise enough to find `C42` and `W9` together.

## 8.2.8.1 Size the work from chunks and traffic

For an illustrative estimate, 10 million source documents averaging six indexed chunks create 60 million embedding records. At 768 coordinates and four bytes per coordinate, raw vectors total `60,000,000 × 768 × 4 = 184.32 GB` in decimal units. Two stored copies give 368.64 GB of raw vectors. These figures exclude identifier and metadata storage, underlying content, graph or partition index structures, logs, temporary rebuilds, and headroom. How many bytes are resident in memory depends on the index design. With twelve equally sized partitions, each holds five million vectors or 15.36 GB of raw vectors before those additions. Corpus skew and long or multimodal documents can make the real sizes uneven. Sample the distribution of chunks per source as well as the average.

A **partition** is a subset of records. A **shard** is a partition served as a unit that can be distributed across nodes. A **replica** is another copy of a shard. Shards let work and data spread across capacity. Replicas address availability or read throughput and add storage. Measure the actual corpus size, per-tenant read and update rates, and query selectivity, meaning which fraction of the data a filter can match. For Guide, the retrieval route includes authenticated tenant scope and the relevant policy period. Partitioning by tenant or routing small tenants into shared shards can reduce fan-out, the number of shards contacted per query. A very large or busy tenant may need multiple shards. Hashing document IDs across all shards spreads writes evenly in some workloads and can make one tenant's query search many more shards.

## 8.2.8.2 Use layers that correspond to what the user asked for

A **tiered index** organizes data or workloads into layers that receive different treatment. Guide can serve current policy through a fast active index and keep historical versions in another searchable tier. The routing rule follows the request's effective date and the source catalogue. Sending an as-of query directly to the relevant history tier avoids competition from newer policies. Searching an archive opportunistically after a current shard times out cannot confirm the current approver. Workload tiering can also mean keeping large tenants on dedicated shards and routing many small tenants to a shared pool. The shared pool still requires the tenant filter. Qdrant's tiered multitenancy is one documented implementation of that distinction.

A **hierarchical index** connects levels of content such as tenant, manual, section, and chunk. A broad query can select likely manuals or sections before searching their detail. A known policy ID can jump directly to a leaf, the detailed record at the bottom of the hierarchy. Parent summaries can make a manual easier to find. They may omit a small exception, so verify precise claims against source leaves and test whether restrictive routing misses those leaves. RAPTOR explores a model-built tree of summaries as a different version of multilevel retrieval. Guide would still evaluate real scope, coverage, and cost on its own corpus.

```text
Trusted tenant and effective date -> route
    current    -> current shards -> merge eligible hits
    historical -> archive shards -> verify dated source
    broad task -> select parents -> fetch scoped leaves
```

Fan-out can reduce the chance that one route misses evidence and increase the number of dependencies that must reply before a deadline. For exact search over disjoint shards under the same scoring and tie-break rule, the global top `k` is contained in the union of each shard's exact top `k`. If an item is below `k` on its own shard, at least `k` distinct items there outrank it. Approximate or inconsistently filtered shard results weaken that guarantee. During resharding or a dual read, deduplicate the same versioned chunks, verify which shard and index versions answered, and apply an agreed policy if any expected shard fails.

## 8.2.8.3 Merge the results that actually arrived

The fixture's `routes` dictionary gives `(tenant, tier)` an explicit list of expected shards. The replies have already been scoped and scored on the same scale. The merge remembers the best observed score for each immutable chunk ID. In the current path, `C42` is temporarily duplicated across both shards. It occupies one position after the merge. `W8` in the archive and `OTHER-W9` from another tenant are outside the route, so their higher scores cannot influence the result.

```python
if shard not in replies:
    missing.append(shard)
    continue
for chunk_id, score in replies[shard]:
    if chunk_id not in best or score > best[chunk_id]:
        best[chunk_id] = score
```

When `acme-b` is missing, the code can still return `C42` and `E42`. It also marks that the search lacked a required shard. A returned empty list from `acme-b` means that shard responded successfully with no hits under the applied search. Run `python code/8.2.8/merge_shard_results.py` with Python 3.13. The run models routing, deduplication, and partial-result accounting. It executes no distributed query. [merge_shard_results.py](code/8.2.8/merge_shard_results.py)

```python file=merge_shard_results.py
"""Route and combine prepared shard responses for Guide's synthetic index."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    hits: tuple[tuple[str, float], ...]
    missing_shards: tuple[str, ...]


def collect(routes, replies, tenant, tier, limit):
    expected = routes[(tenant, tier)]
    missing = []
    best = {}
    for shard in expected:
        if shard not in replies:
            missing.append(shard)
            continue
        for chunk_id, score in replies[shard]:
            if chunk_id not in best or score > best[chunk_id]:
                best[chunk_id] = score
    ranking = sorted(best.items(), key=lambda row: (-row[1], row[0]))
    return SearchResult(tuple(ranking[:limit]), tuple(missing))


def main():
    routes = {
        ("acme", "current"): ("acme-a", "acme-b"),
        ("acme", "historical"): ("acme-archive",),
    }
    replies = {
        "acme-a": (("C42", 0.80), ("E42", 0.62)),
        "acme-b": (("W9", 0.93), ("C42", 0.80)),
        "acme-archive": (("W8", 0.96),),
        "other-tenant": (("OTHER-W9", 0.99),),
    }
    current = collect(routes, replies, "acme", "current", 2)
    assert current == SearchResult((("W9", 0.93), ("C42", 0.80)), ())
    historical = collect(routes, replies, "acme", "historical", 2)
    assert historical == SearchResult((("W8", 0.96),), ())
    partial_replies = {key: rows for key, rows in replies.items() if key != "acme-b"}
    partial = collect(routes, partial_replies, "acme", "current", 2)
    assert partial == SearchResult((("C42", 0.80), ("E42", 0.62)), ("acme-b",))
    zero_hits = collect(routes, {**replies, "acme-b": ()}, "acme", "current", 2)
    assert not zero_hits.missing_shards
    print(f"Current: {current}")
    print(f"Historical: {historical}")
    print(f"Shard unavailable: {partial}")


if __name__ == "__main__":
    main()
```

The current route returned `W9, C42`, the historical route returned `W8`, and the degraded current route named `acme-b` as missing. Whether to return a supported partial answer or a temporary failure depends on what the caller needed and which evidence is missing. To test a real deployment, compare approximate filtered recall with an exact labeled sample, and record end-to-end p95 and p99, the 95th and 99th percentiles. Include hot tenants, historical queries, ingest spikes, a missing replica, and rebalancing. Track per-shard size and work instead of deriving capacity from total record count alone.

## 8.2.8.4 Try it during a dual read

A new index uses a different embedding model and the migration team wants to merge old and new shard scores, keeping the numerically largest `top_k`. What should Guide verify before doing that?

**Worked answer.** Scores from the two spaces may have different scales and rankings even with the same dimensions. Use matched query and index encoders, and compare complete old and new routes on the same cases. If both contribute candidates deliberately, evaluate a compatible fusion or common reranking stage and keep revision and authorization checks. Test the new route separately before switching traffic. The corpus can still live outside the model when there is no reason to query all of it for a given task.

## Sources

- Describes dividing records into partitions and pruning partitions based on query predicates. [PostgreSQL 18, Table Partitioning](https://www.postgresql.org/docs/18/ddl-partitioning.html)
- Qdrant documents shared filters, dedicated shards, and tiered multitenancy. [Choose a Multitenancy Design](https://qdrant.tech/documentation/deploy-and-scale/multitenant-search/)
- Sarthi et al., 2024. Studies multilevel retrieval over a tree of source text and summaries. [RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval](https://arxiv.org/abs/2401.18059)
- Describes Pinecone’s sharding and replication and how performance depends on filters, corpus, and workload. [Dedicated read nodes overview](https://docs.pinecone.io/guides/optimize/dedicated-read-nodes/overview)

Verified on: 2026-12-28
