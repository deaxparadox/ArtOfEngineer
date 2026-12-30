from collections import Counter
from dataclasses import dataclass

WINDOW_END = 10
RETIRE_AT = 15


@dataclass(frozen=True)
class Dispatch:
    event_id: str
    site: str
    occurred: int


class DispatchWindow:
    def __init__(self):
        self.progress = {"feed_a": 0, "feed_b": 0}
        self.seen = set()
        self.counts = Counter()
        self.publications = []
        self.reconcile = set()

    @property
    def watermark(self):
        return min(self.progress.values())

    def publish(self):
        revision = len(self.publications) + 1
        self.publications.append((revision, self.watermark, dict(sorted(self.counts.items()))))

    def advance(self, feed, minute):
        before = self.watermark
        if minute < self.progress[feed]:
            raise ValueError("Feed progress cannot move backward")
        self.progress[feed] = minute
        after = self.watermark
        if before < WINDOW_END <= after:
            self.publish()
        if before < RETIRE_AT <= after:
            self.counts.clear()
            self.seen.clear()

    def deliver(self, event):
        if not 0 <= event.occurred < WINDOW_END:
            return
        if self.watermark >= RETIRE_AT:
            self.reconcile.add(event.event_id)
            return
        if event.event_id in self.seen:
            return
        self.seen.add(event.event_id)
        self.counts[event.site] += 1
        if self.watermark >= WINDOW_END:
            self.publish()


def recount(deliveries):
    sites = {
        event.event_id: event.site
        for event in deliveries
        if 0 <= event.occurred < WINDOW_END
    }
    return dict(sorted(Counter(sites.values()).items()))


def main():
    e1 = Dispatch("e1", "A", 2)
    e2 = Dispatch("e2", "B", 4)
    e3 = Dispatch("e3", "A", 7)
    e5 = Dispatch("e5", "B", 9)
    window = DispatchWindow()
    window.deliver(e1)
    window.deliver(e2)
    window.advance("feed_b", 7)
    window.advance("feed_a", 10)
    assert window.watermark == 7 and window.publications == []
    window.advance("feed_b", 10)
    window.deliver(e3)
    window.deliver(e1)
    window.advance("feed_a", 15)
    assert window.watermark == 10 and window.seen == {"e1", "e2", "e3"}
    window.advance("feed_b", 15)
    window.deliver(e5)
    assert window.publications == [(1, 10, {"A": 1, "B": 1}), (2, 10, {"A": 2, "B": 1})]
    assert not window.seen and not window.counts
    assert window.reconcile == {"e5"}
    repaired = recount([e1, e2, e3, e1, e5])
    assert repaired == {"A": 2, "B": 2}
    print("Window versions:", window.publications)
    print("After state expiry:", sorted(window.reconcile), "| Recount:", repaired)


if __name__ == "__main__":
    main()
