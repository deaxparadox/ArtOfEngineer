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
