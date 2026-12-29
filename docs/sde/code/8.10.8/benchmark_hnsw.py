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
