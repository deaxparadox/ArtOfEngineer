<a id="topic-8-10-5"></a>
# 8.10.5 Exact vs approximate nearest-neighbor search

Guide indexes one current Site A handbook and exact vector search feels immediate. Then it takes on manuals from every site. The approver query is unchanged. What changed is how many vectors Guide has to compare before it can tell whether W10 belongs in the answer.

## 8.10.5.1 Establish what the exact answer means

Pick a corpus snapshot, eligibility rules, a query vector, a scoring rule, and a result depth `k`. For a small Site A snapshot, suppose Guide has these cosine similarities. The numbers are illustrative.

```text
Passage   cosine   eligible for current Site A reader
W9         0.95    no, superseded
W10        0.92    yes
C42        0.83    yes
E42        0.68    yes
MAP        0.64    yes
```

At `k = 2`, exact search returns W10 and C42. W9 has the largest score and is outside the eligible set. Some exact procedures can prove that discarded regions cannot contain a better result. The reference method here scores every eligible item, then keeps the largest two. For `N` dense vectors of width `d`, exhaustive scoring does work proportional to `N × d` for a single query. Collecting the largest `k` adds selection work. Batching, optimized numeric kernels, and restrictive filters can make a flat scan practical.

The guarantee concerns the stated scoring rule. C42 can be the exact second neighbor for the approver question and still be secondary to W10 as evidence. Keep human relevance judgments separate from the exact neighbors used to test the search algorithm.

## 8.10.5.2 Skip work and see what the shortcut costs

An **approximate nearest-neighbor search**, or **ANN**, limits which rows it scores or visits. Suppose the search begins near MAP, examines E42 and C42, then runs out of exploration budget before it reaches W10. It can sort the candidates it saw perfectly and still return C42 and E42. One of the two exact neighbors is present, so the **index recall at 2** for this query is `1/2`.

This failure is why Guide keeps an exact reference configuration after adopting ANN. Compare both against the same candidate universe and embedding version. If the ANN output contains C42 and E42 because the index used an older snapshot where W10 was absent, the comparison measures a freshness difference. If both snapshots contain W10 and only ANN misses it, the search budget or index structure is a plausible cause. A tie at the cutoff needs a stated policy, for example sorting by stable ID in the reference and allowing equivalent distances when testing tied results.

Guide can run exact search for a small, highly selective site and ANN for wide searches. A small tenant can fit in a simple indexed metadata lookup followed by a flat comparison. A tenant with millions of eligible rows often justifies more infrastructure. Keep the decision tied to measured eligible counts, request volume, and latency. The worked benchmark in [8.10.8](QA-8.10.8-benchmark-approximate-retrieval.md#topic-8-10-8) holds the metric and vectors constant so the index effect is visible.

## 8.10.5.3 Try two different recall denominators

Assume W10 is the only passage labeled relevant by a reviewer. Exact top two is `[W10, C42]`; ANN returns `[W10, E42]`. What did the ANN lose?

**Worked answer.** Index recall at two is `1/2`. The ANN retained one exact neighbor. Evidence recall at two is `1/1`, since the relevant W10 survived. If the search instead returned C42 and E42, index recall would still be `1/2` and evidence recall would be zero. To tune which neighbors survive the budget, it helps to understand where an approximate index spends its comparisons.

## Sources

- Faiss identifies flat exhaustive indexes and non-exhaustive search structures. [Faiss indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)
- Faiss discusses circumstances where building an index may cost more than it saves and identifies exact options. [Guidelines to choose an index](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index)

Verified on: 2026-12-29
