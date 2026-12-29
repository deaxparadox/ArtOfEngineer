<a id="topic-8-10-12"></a>
# 8.10.12 Embedding-version migration with rollback

Guide wants to improve paraphrase retrieval for “weekend signoff.” The existing index stores 384-dimensional vectors, and the proposed model emits 768 coordinates. A new query vector has no valid dot product with an old document vector of a different width. Even if both models used 384 dimensions, their coordinates could represent different learned spaces. Updating the encoder and index as two independent configuration edits would leave some requests using an incompatible pair.

## 8.10.12.1 Build the new search path while the old one serves

Treat the model, query and document preprocessing, normalization, score convention, and index target as one versioned contract. Backfill the new index from a consistent source snapshot at a known event offset. Then replay later changes, including metadata updates and deletions. The governed source text and provenance stay addressable through stable identifiers from [8.10.9](QA-8.10.9-stable-identifiers-provenance-and-citations.md#topic-8-10-9). The new index gets its own vector rows and search parameters.

```text
Source snapshot at 100 -> encode v2 -> guide-v2
Events 101 onward      -> update guide-v1 and guide-v2
Request route          -> model + metric + matching index
```

Use monotonic per-document revisions when backfill and live updates overlap. A W10 backfill can finish after a newer W11 tombstone. It must not overwrite W11. Verify gap-free progress, current searchable revisions and permission scope, expected dimensions, and coverage. Compare both paths using the same held-out evidence judgments and representative queries. A **shadow request** runs the candidate configuration without showing that answer to the user. It can reveal misses and track extra latency before a canary, which serves the new route to a small portion of production traffic. Raw similarity scores across the two spaces need their own calibration.

## 8.10.12.2 Switch one request-scoped route

Suppose the source is at event 104. The new index has made all events through 103 visible. Guide refuses to switch; a permission change at 104 could otherwise be stranded. Once v2 is confirmed visible through 104, a route change selects its matching query model and index for new requests. An in-flight request that already captured v1 keeps that route so its query embedding and search remain compatible.

The sample stores the route as a frozen data class, an object whose fields this code cannot reassign. A `Lock` protects reading the pointer and checking the active source head during a switch. Here is the part that couples the decision and the update.

```python
with self._lock:
    if self._indexed_through.get(target.index, 0) < self._published_through:
        raise ValueError(f"{target.index} has not caught up")
    self._active = target
```

Run [switch_embedding_generation.py](code/8.10.12/switch_embedding_generation.py) with the Python 3.13 standard library. Its methods accept already-verified contiguous prefixes, and the test delivers them explicitly. The lock models a single-process configuration authority. A deployed multi-replica router needs a shared, atomic configuration operation or an equivalent coordinated rollout, with each request pinning one coherent configuration. A search-store alias can swap index pointers within that store. It does not itself pin a query encoder running in another service.

```python file=switch_embedding_generation.py
from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class SearchRoute:
    model: str
    dimensions: int
    index: str
    metric: str


class Router:
    def __init__(self, initial, published_through, indexed_through):
        self._lock = Lock()
        self._active = initial
        self._published_through = published_through
        self._indexed_through = dict(indexed_through)

    def request_route(self):
        with self._lock:
            return self._active

    def record_source_head(self, offset):
        with self._lock:
            self._published_through = max(offset, self._published_through)

    def record_visible_prefix(self, index, offset):
        with self._lock:
            self._indexed_through[index] = max(offset, self._indexed_through.get(index, 0))

    def switch(self, target):
        with self._lock:
            if self._indexed_through.get(target.index, 0) < self._published_through:
                raise ValueError(f"{target.index} has not caught up")
            self._active = target


def expect_lag(router, target):
    try:
        router.switch(target)
    except ValueError as error:
        print(error)
    else:
        raise AssertionError("route switched while its index was behind")


def main():
    old = SearchRoute("embed-v1", 384, "guide-v1", "cosine")
    new = SearchRoute("embed-v2", 768, "guide-v2", "cosine")
    router = Router(old, 104, {old.index: 104, new.index: 103})
    in_flight = router.request_route()
    expect_lag(router, new)

    router.record_visible_prefix(new.index, 104)
    router.switch(new)
    assert router.request_route() == new
    assert in_flight == old
    print("in flight:", in_flight.model, "new requests:", router.request_route().model)

    # Offset 105 represents a deletion made after cutover.
    router.record_source_head(105)
    router.record_visible_prefix(new.index, 105)
    expect_lag(router, old)
    router.record_visible_prefix(old.index, 105)
    router.switch(old)
    assert router.request_route() == old
    print("rollback:", router.request_route().index)


if __name__ == "__main__":
    main()
```

## 8.10.12.3 Keep a rollback path that can still serve current data

In the run, v2 became active when it reached 104. Then event 105 deleted a policy. The rollback to v1 was rejected because v1 had not applied that event. After v1 confirmed visibility through 105, rollback used the original model and its now-current index. With a live traffic switch, keep the old writer or resumable change stream active during the rollback window. Retire old data only after the window and retention checks, and keep the current authority check in either serving route.

Namespace cached query vectors by embedding contract and cached search results by search generation and caller scope. Include the model and generation in internal traces. Otherwise a successful configuration change can still reuse request artifacts from the previous search space.

## 8.10.12.4 Try an out-of-order confirmation

The v2 index reports that it processed event 105 and has no confirmation for 104. The old route has applied both. Which route is eligible to serve, and what would you measure after v2 catches up?

**Worked answer.** A report for 105 alone does not raise the contiguous v2 prefix above 103. Keep routing to the old path and reconcile 104. After the gap is closed and the resulting state is searchable, test whether v2 finds the right evidence for each query category under the same scope, with timestamps and candidate stages available for diagnosis. That comparison also needs controls for changes to chunking, rewriting, and reranking.

## Sources

- Faiss describes the metric and normalization contract for vector comparison. [MetricType and distances](https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances)
- Elastic documents atomic alias actions within the search store. [Aliases](https://www.elastic.co/docs/manage-data/data-store/aliases#multiple-actions)
- Python 3.13 documents lock objects and their context manager protocol. [threading](https://docs.python.org/3.13/library/threading.html#lock-objects)

Verified on: 2026-12-29
