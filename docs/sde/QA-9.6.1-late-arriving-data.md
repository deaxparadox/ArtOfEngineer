<a id="topic-9-6-1"></a>
# 9.6.1 Late-arriving data

The supervisor saw a first report of one dispatch at Site A for the 09:00–09:10 interval. Then the offline scanner uploaded `e3`, a departure from 09:07. In [9.1.3 Batch vs streaming](QA-9.1.3-batch-vs-streaming.md#topic-9-1-3), Acme gave the live report a fixed deadline to handle corrections. Now two feeds report their progress independently. The report has to decide when it has heard enough from both, and how long it can still accept a correction.

## 9.6.1.1 Wait for evidence of progress in both feeds

**Event time** is when a dispatch occurred. **Arrival time** says when its record reached the pipeline. Assigning `e3` to a window by arrival would move it into 09:10–09:20, although the parcel left at 09:07. Acme assigns rows by event time and uses progress reported by each source to decide when to publish.

A **watermark** represents the stream processor's estimate of progress in event time. A source watermark of 10 says earlier records are expected to have arrived by now. An offline scanner or an imperfect estimate can still violate that expectation. Acme's simulated processor combines two feed watermarks by taking their minimum. If feed A reports 10 and feed B reports 7, the combined watermark is 7. An A update alone supplies no new evidence about B. When B reports 10, the combined watermark reaches the end of the first window and the pipeline emits an initial result. An **event-time trigger** is a rule that runs a publication when that watermark crosses a boundary.

A feed that is idle can hold the minimum in place. Some stream engines can explicitly mark an idle input so it is temporarily excluded from the minimum. That can improve timeliness when a feed has gone quiet. If the idle input returns with older records, the pipeline needs its late-data policy. Encountering one newer event on another feed is insufficient evidence that the quiet feed has finished.

## 9.6.1.2 Publish corrections while the window state is available

Acme retains the running counts and the set of already counted IDs until the combined watermark reaches 15. That is five minutes of **allowed lateness** in event-time progress beyond the end of the window in this lab. The watermark need not advance at the same speed as a wall clock. Before 15, a new record within the first window can revise the count.

| What changes | Combined watermark | Outcome for 09:00–09:10 |
| --- | ---: | --- |
| A reports 10, B remains at 7 | 7 | Wait for B |
| B reports 10 | 10 | Publish revision 1 with A=1 and B=1 |
| `e3` arrives, having occurred at minute 7 | 10 | Publish revision 2 with A=2 and B=1 |
| A reports 15 while B stays at 10 | 10 | Retain the counts and seen IDs |
| B reports 15 | 15 | Release live state for the window |
| `e5` arrives, having occurred at minute 9 | 15 | Request reconciliation for the original window |

Both revisions have the same watermark because `e3` changed the evidence without moving the progress boundary. The example records a separate revision number. The dashboard can replace the old count with revision 2 instead of adding it to revision 1.

The following excerpt shows the checks in the live handler after it confirms the event belongs to the first window. The set tracks accepted IDs while the window is live.

```python
if self.watermark >= RETIRE_AT:
    self.reconcile.add(event.event_id)
    return
if event.event_id in self.seen:
    return
self.seen.add(event.event_id)
self.counts[event.site] += 1
if self.watermark >= WINDOW_END:
    self.publish()
```

The retry of `e1` after the first publication finds the ID already present, so A remains at two after the correction. When `e5` arrives after state has been released, the live path has insufficient detail to revise the count safely. It records a marker for a historical rebuild. Acme reads the retained deliveries, deduplicates by event ID, and recounts the window. That gives A=2 and B=2. See [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3) for how to stage and publish a replacement.

## 9.6.1.3 Choose when an answer can change

Run [reconcile_late_dispatches.py](code/9.6.1/reconcile_late_dispatches.py) with `python code/9.6.1/reconcile_late_dispatches.py`. It was tested with Python 3.13.11. It uses injected feed updates for one window and assumes a repeated ID always has the same event payload. The run verifies the two live publications, the release of window state after both feeds advance, and the corrected historical count. In a deployed pipeline, the archive and the reconciliation request need durable storage, and publishing a correction needs a stable key and version.

A dashboard used for staffing can show a provisional value as soon as it helps someone act. A reconciled report used for billing can wait for a stronger source boundary. Keeping live state longer permits more corrections and uses more memory and storage. Track the age of the slowest feed and the rates of late and very late events to see whether the policy meets the report's needs.

## 9.6.1.4 Try it yourself

Feed B goes quiet with a watermark of 7, while feed A reports 18. In the lab, does the first result publish or expire? What would change if Acme safely excluded B as idle?

<details>
<summary>Worked answer</summary>

With both feeds included, the combined watermark stays at 7. The first result has yet to publish, and its state remains live. If Acme excluded B, the combined watermark could jump to 18. That crosses both the publish boundary at 10 and the retirement boundary at 15. A later B record for the first window would need reconciliation. The operator should choose an idle policy with that cost in mind.

</details>

Time determines the window an event belongs to. The next lesson uses input position and event identity to decide whether the same event should contribute again. [9.6.2 Exactly-once vs at-least-once processing](QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2)

## 9.6.1.5 Complete runnable example

```python file=reconcile_late_dispatches.py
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
```

## Sources

- [Apache Beam Programming Guide, Watermarks and late data](https://beam.apache.org/documentation/programming-guide/#watermarks-and-late-data). Explains time domains, watermark progress, and allowed lateness.
- [Apache Beam Programming Guide, Triggers](https://beam.apache.org/documentation/programming-guide/#triggers). Explains publication rules and repeated outputs for a window.
- [Apache Flink, Generating Watermarks](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/#dealing-with-idle-sources). Describes the minimum of parallel watermarks and idle-source handling.

Verified on: 2026-12-30
