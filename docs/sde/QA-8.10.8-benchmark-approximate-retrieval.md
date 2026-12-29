<a id="topic-8-10-8"></a>
# 8.10.8 Benchmark approximate retrieval against exact retrieval on a sample

Guide can make its graph search faster by reducing how widely it searches. Before changing the live setting, the engineer needs to know what disappears. Build a flat index and a graph from the same sample. Let the flat index answer first so each approximate response has a reference with the same metric.

## 8.10.8.1 Keep the sample fixed while changing search breadth

The lab builds 12,000 synthetic 48-dimensional vectors around 24 centers. It generates 100 new queries from the same centers with independent noise. The centers mimic coarse topics such as badge expiry and weekend access. Each stored row gets an integer ID from its insertion position. Both indexes add rows in the same order, so IDs are directly comparable. Normalizing rows and queries lets both perform inner-product search with cosine rankings, as in [8.10.4](QA-8.10.4-embedding-normalization-and-similarity.md#topic-8-10-4).

```python
exact = faiss.IndexFlatIP(DIMENSIONS)
graph = faiss.IndexHNSWFlat(DIMENSIONS, 16, faiss.METRIC_INNER_PRODUCT)
graph.hnsw.efConstruction = 80
```

The flat index compares with every vector. The graph uses 16 as its connectivity setting and 80 for construction breadth. Build the graph once so the query sweep changes only `efSearch`. The script measures the time in `add` and the serialized byte count. The size of the serialized data includes the index layout and can differ from resident memory, which includes allocator overhead and other live state.

## 8.10.8.2 Measure what survives and how long it takes

Each configuration warms up on eight queries. It then runs the same 100 queries one at a time, timing the search call and saving each set of up to ten row IDs. Faiss can return negative sentinel IDs for missing neighbors, which the script excludes. If exact returns ten and HNSW returns eight of them, that query contributes `8/10` to average recall. Intersect the sets per query before adding up the hits. Comparing the set of all IDs across queries would give credit when the right passage is found for the wrong request.

Run the complete [benchmark_hnsw.py](code/8.10.8/benchmark_hnsw.py) with Python 3.13, NumPy 2.3.5, and Faiss CPU 1.13.2. The lab runs on one Faiss thread and needs no service.

```sh
python -m pip install 'numpy==2.3.5' 'faiss-cpu==1.13.2'
python code/8.10.8/benchmark_hnsw.py
```

```python file=benchmark_hnsw.py
from statistics import median
from time import perf_counter_ns

import faiss
import numpy as np

ROWS = 12_000
DIMENSIONS = 48
QUERIES = 100
K = 10


def make_fixture():
    rng = np.random.default_rng(81)
    centers = rng.normal(size=(24, DIMENSIONS)).astype("float32")
    rows = centers[rng.integers(len(centers), size=ROWS)]
    queries = centers[rng.integers(len(centers), size=QUERIES)]
    rows += rng.normal(scale=0.8, size=rows.shape).astype("float32")
    queries += rng.normal(scale=0.8, size=queries.shape).astype("float32")
    faiss.normalize_L2(rows)
    faiss.normalize_L2(queries)
    return rows, queries


def timed_search(index, queries):
    index.search(queries[:8], K)
    times_us, ranked_ids = [], []
    for query in queries:
        started = perf_counter_ns()
        _, ids = index.search(query.reshape(1, -1), K)
        times_us.append((perf_counter_ns() - started) / 1_000)
        ranked_ids.append(set(int(row_id) for row_id in ids[0] if row_id >= 0))
    return median(times_us), ranked_ids


def overlap_at_k(expected, found):
    return sum(len(exact & approx) for exact, approx in zip(expected, found, strict=True)) / (
        len(expected) * K
    )


def main():
    faiss.omp_set_num_threads(1)
    rows, queries = make_fixture()
    exact = faiss.IndexFlatIP(DIMENSIONS)
    graph = faiss.IndexHNSWFlat(DIMENSIONS, 16, faiss.METRIC_INNER_PRODUCT)
    graph.hnsw.efConstruction = 80

    for label, index in (("FlatIP", exact), ("HNSW", graph)):
        started = perf_counter_ns()
        index.add(rows)
        build_ms = (perf_counter_ns() - started) / 1_000_000
        kib = faiss.serialize_index(index).nbytes / 1024
        print(f"{label} build={build_ms:.1f} ms serialized={kib:.1f} KiB")

    exact_us, expected = timed_search(exact, queries)
    assert all(len(ids) == K for ids in expected)
    assert overlap_at_k(expected, expected) == 1.0
    print(f"FlatIP median={exact_us:.1f} us recall@{K}=1.000")

    for breadth in (10, 40, 120):
        graph.hnsw.efSearch = breadth
        approx_us, found = timed_search(graph, queries)
        recall = overlap_at_k(expected, found)
        assert 0 <= recall <= 1
        print(f"HNSW efSearch={breadth:3} median={approx_us:.1f} us recall@{K}={recall:.3f}")


if __name__ == "__main__":
    main()
```

## 8.10.8.3 Read the trade-off in one local run

| Search | Median search time | Index recall@10 |
| --- | ---: | ---: |
| Flat exact | 209.6 µs | 1.000 |
| HNSW breadth 10 | 42.1 µs | 0.848 |
| HNSW breadth 40 | 78.2 µs | 0.992 |
| HNSW breadth 120 | 140.2 µs | 1.000 |

The measured flat build took 2.4 ms and serialized to 2,250.0 KiB. The graph build took 1,000.3 ms and serialized to 3,939.0 KiB. Search at breadth 10 recovered 848 of the 1,000 exact-neighbor slots. At breadth 40 it recovered 992. In that run the wide search recovered all 1,000 slots. These are observations from a synthetic sample and one process, with no filters, live updates, or contention. Timing changes with hardware and process load. The script checks the denominator and valid recall range without hard-coding a latency or recall target for ANN.

An evaluation for Guide would sample held-out queries from production-like categories, use the same eligible snapshot for both paths, and repeat runs under realistic concurrency. Record build resources and retrieval latency percentiles, including p95, the time at or below which roughly 95% of observations fall. With a policy question, also check whether the missing neighbors contain the only relevant approval clause. The overall overlap and a business-critical miss can move in different directions.

## 8.10.8.4 Try a filtered benchmark

How would you benchmark search for a tenant with 200 eligible rows among those 12,000? Why would it be misleading to filter the exact global top ten and use the survivors as reference?

**Worked answer.** Build the exact reference over the 200 eligible rows or apply the equivalent exact predicate before ranking. Some eligible neighbors can be below the unfiltered global top ten. Filtering that global list excludes them before the reference has a chance to count them. Compare the actual production filter path against the eligible baseline and track both fills and overlap. Guide also needs identifiers it can compare across index rebuilds, where plain insertion positions will move.

## Sources

- Faiss documents flat inner-product and HNSW indexes and their parameter choices. [Faiss indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)
- Faiss explains search parameter tuning against known answers and serialization. [Index I/O, cloning and hyperparameter tuning](https://github.com/facebookresearch/faiss/wiki/Index-IO,-cloning-and-hyper-parameter-tuning)
- The tested release is distributed as a Python CPU package. [Faiss CPU 1.13.2](https://pypi.org/project/faiss-cpu/1.13.2/)

Verified on: 2026-12-29
