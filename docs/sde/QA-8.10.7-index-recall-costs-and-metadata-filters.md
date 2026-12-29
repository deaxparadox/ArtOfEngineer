<a id="topic-8-10-7"></a>
# 8.10.7 Index recall, memory, build/update cost, and metadata-filter interactions

Guide used the same approximate index for every site. Global index recall looked good. A Site A test needed five passages and returned two. Its trace showed 40 candidates visited in the retrieval pool and only two satisfying the site predicate. There were five eligible near neighbors in the corpus. The important number was how many eligible rows the search saw before it stopped.

## 8.10.7.1 Count neighbors inside the filter

A **metadata filter** restricts retrieval by attributes such as tenant, site, or active revision. Its **selectivity** here means the fraction of rows satisfying it. At 5% selectivity, a pool of 40 candidates would contain two eligible rows on average *if* eligibility were independent of where the candidates fall. The actual pool could have zero or many more because sites and topics cluster. Increasing a pool to 100 gives an expected count of five under that assumption and still does not guarantee five.

To measure filtered index recall, construct the exact top five **inside the same filter** and measure its overlap with the retrieved set. If the approximate index returns two and one belongs to exact top five, its index recall at five is `1/5` and its **fill rate** is `2/5`. If the eligible set had only two rows in total, those same counts would need a denominator of two. Report actual eligible scarcity separately from a failure to find available rows.

## 8.10.7.2 Locate the stage where the filter runs

A global search followed by a fixed top-list filter never sees eligible neighbors beyond the list. A restricted or filter-aware search can spend effort in the eligible subset. Engines implement this in several ways. A separate partition or a partial index can physically restrict the graph to a stable subset. Some engines use filter-aware traversal, which can still visit ineligible nodes as routes to eligible neighbors. An iterative index scan can ask the engine to explore further after filtering leaves too few results, within configured limits.

```text
Global pool -> apply Site A predicate -> 2 eligible
Filtered exact reference             -> 5 eligible
Wider iterative search               -> test and count
```

In pgvector, filtering of approximate index results can happen after an index scan, and iterative index scans are available from 0.8.0. Check the actual plan and test your predicate. For narrow filters a conventional metadata index followed by an exact vector sort can be faster and reliable. Partial indexes are candidates when the set of filter values is small and stable. Creating one graph per small, changing tenant multiplies build and maintenance work. See [8.2.4 Vector stores](QA-8.2.4-vector-stores-pgvector-and-pinecone.md#topic-8-2-4).

An access decision applies to all paths that can disclose evidence. More candidates can improve coverage under an authorized query. The wider pool remains internal, with authoritative permission checks before text enters a reranker, context, cache response, or citation.

## 8.10.7.3 Track what the build leaves behind

At one million vectors of width 768, storing four-byte floats alone costs `1,000,000 × 768 × 4` bytes, about 2.86 GiB. A flat index needs its vector payload. A graph also needs links, layer bookkeeping, and IDs. If a hypothetical layout kept 32 four-byte neighbor IDs per row at the bottom level, those IDs alone would add about 122 MiB. This is arithmetic for a chosen layout. Measure the real index, process memory, and on-disk size, particularly while two generations coexist during rebuild.

Adding an HNSW vector typically entails neighbor searches and link updates. In IVF the trained centroids direct an insert into a list. A shift in the data and uneven lists can justify a rebuild. Compare initial build duration, peak build memory, per-update throughput, and recall after a realistic mix of writes and deletions. Deletion also depends on the implementation. Faiss HNSW has no native removal operation, while database-backed indexes can account for deleted rows and still need maintenance. Large corpora can spend more on rebuilds, replicas, or live updates than on steady-state query work.

## 8.10.7.4 Try a tenant that shrank

Guide stops seeing the full five hits immediately after a site revokes access to most weekend manuals. What comparison should it run first?

**Worked answer.** Recompute exact neighbors with the *new* authorization scope. If only three documents are eligible, three is the full result in that scope. If five are eligible and the approximate path finds two, check fill rate and overlap and compare a wider scan with exact search over the filtered set. Evaluate the two paths under the same updated scope. A reproducible benchmark starts by holding those conditions steady before changing search breadth.

## Sources

- pgvector documents filtering, iterative scans introduced in 0.8.0, and partial index and partition approaches. [pgvector filtering and iterative index scans](https://github.com/pgvector/pgvector#filtering)
- Microsoft documents the effects of filter placement and selectivity on vector queries. [Vector query filters](https://learn.microsoft.com/en-us/azure/search/vector-search-filters)
- Faiss compares index storage and describes its HNSW removal limitation. [Faiss indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)

Verified on: 2026-12-29
