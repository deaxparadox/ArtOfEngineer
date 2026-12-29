<a id="topic-9-1-3"></a>
# 9.1.3 Batch vs streaming

A shift lead wants to know by 09:15 whether Site A has fallen behind. Acme's first report runs at the end of every ten minutes. At 09:10 it counts one dispatch for Site A. Two minutes later the scanner is back online and the second dispatch is available, but the dashboard will show two only after the 09:20 run. If the staff assignment happens at 09:15, that difference matters.

## 9.1.3.1 A finite input makes a straightforward job

A **batch** runs over a bounded set of input, such as a finished export or all deliveries received before a fixed cutoff. Each run can finish once it processes that set. The live scanner feed may continue all day. A scheduled job can still make a finite batch from it by recording where to stop reading.

Acme counts dispatches in the interval beginning at 09:00 and ending just before 09:10 UTC. Minutes in the example are offsets from 09:00.

| Delivery | Site | Event minute | Arrival minute |
| --- | --- | --- | --- |
| `e1` | A | 2 | 3 |
| `e2` | B | 4 | 6 |
| `e1` retry | A | 2 | 8 |
| `e3` | A | 7 | 12 |

The time a scan happened is **event time**, and the time the pipeline receives the record is **arrival time**. **Processing time** is the time at the step that handles it. A busy worker can process an event after it arrives. The simulation handles each delivery at arrival, so the last two times coincide here. An interval used for grouping is a **window**. The application chooses window membership by event time because the supervisor asks what happened during the shift, independent of when the network recovered.

Here is the batch excerpt. `in_window` tests `0 <= delivery.occurred < WINDOW_END`, with `WINDOW_END = 10`.

```python
sites = {
    row.event_id: row.site
    for row in deliveries
    if in_window(row) and row.arrived < cutoff
}
return dict(sorted(Counter(sites.values()).items()))
```

The dictionary keeps one site per event ID. The second delivery of `e1` assigns the same site to the same key. Python's `Counter` tallies the sites in the resulting dictionary. With `cutoff=10`, the dictionary is `{"e1": "A", "e2": "B"}`. With `cutoff=20`, it also has `"e3": "A"`. That next batch can correct a previously published window because Acme runs the computation again over a larger arrival cutoff. A job that processes only the newest files and assigns records to windows from file names could incorrectly add `e3` to 09:10–09:20.

## 9.1.3.2 Keep enough state to revise a result

A **streaming** pipeline keeps processing a potentially unbounded feed. It can accumulate a count as each event arrives. The worker needs a set of seen event IDs to distinguish new information from a retry, and one count per site for the open window. Here is the core of that worker after it chooses the window and checks the correction deadline.

```python
if row.event_id in seen:
    continue
seen.add(row.event_id)
counts[row.site] += 1
if now >= WINDOW_END:
    updates.append((now, dict(sorted(counts.items()))))
```

Minute 3 puts `e1` in `seen` and sets A to 1. Minute 8 leaves A at 1 because the ID is present. At minute 10 a scheduled publication reads A=1 and B=1. When `e3` comes at minute 12, it belongs to the same event-time window. Its new ID increments A to 2, so the worker publishes a replacement count immediately. It copies the counts into each publication. Storing a reference to the live counter would also change the apparent contents of the older publication.

A real stream engine can use a **watermark**, an estimate of how far the input has progressed in event time. A **trigger** is a rule for when to emit a result, such as when the watermark passes the end of a window or when enough processing time elapses for an early update. Late-data rules govern whether subsequent arrivals can create revisions. A watermark and a wall-clock timer answer different questions. Acme's simulation publishes on a wall-clock schedule, and at minute 15 it drops the live counter and seen IDs. That explicit limit on state means the live path needs to hand later deliveries to a separate reconciliation job. See [9.6.1 Late-arriving data](README.md#topic-9-6-1) for the next treatment of that boundary.

## 9.1.3.3 Test the boundary before choosing the latency target

Run [replay_dispatch_window.py](code/9.1.3/replay_dispatch_window.py) with `python code/9.1.3/replay_dispatch_window.py`. It was run with Python 3.13.11 and uses the standard library. The script replays a finite schedule into a one-window state machine, including publication and cutoff ticks even when no event arrives. It assumes that duplicate IDs carry identical data. There is no broker, distributed clock, or durable state in the simulation.

| Policy in the replay | First counts, A and B | Counts including `e3` | A further B scan at 09:09, arriving 09:16 |
| --- | --- | --- | --- |
| Scheduled recount | 1 and 1 at 09:10 | 2 and 1 at 09:20 | A recount with it returns 2 and 2 |
| Live corrections until 09:15 | 1 and 1 at 09:10 | 2 and 1 at 09:12 | Route the event to reconciliation |

For the reconciliation check, the code calls that extra scan `e5`. The live path has already cleared its state at 09:15 and sends `e5` to the reconciliation list. A complete recount that includes it can rebuild the result. A production correction should replace the result for a stable site and window key, or publish a version the reader can order. Adding the whole revised count to the previous one would turn A's 1 followed by 2 into 3.

Streaming can deliver faster changes, while continuous processing needs recoverable input positions, state, and output behavior if a worker fails. A system can process short **micro-batches**, groups of newly arrived records handled at a small interval, inside a continuously running streaming job. Choose the cadence from the action the report serves. A one-minute batch may satisfy Acme's staffing deadline. A nightly audited count can still use a separate reconciliation pass.

## 9.1.3.4 Try it yourself

Suppose a Site B scan occurs at exactly 09:10 and arrives at 09:11. A Site A scan occurs at 09:09 and arrives at exactly 09:15. What happens in the live simulation, and which inputs does the batch at 09:20 use for the first window?

<details>
<summary>Worked answer</summary>

The B scan falls in the next event-time window because the first window excludes minute 10. The simulation models only the first window, so it skips that delivery. The A scan belongs to the first window, but the worker cleared its live state before handling arrivals at 09:15. It sends that ID to reconciliation. The batch at 09:20 admits the A scan because it occurred before 09:10 and arrived before 09:20. It excludes the B scan by event time.

</details>

Arrival cadence tells Acme when records can be processed. The next decision is which transformations need to happen before the data crosses into its analytical store. [9.1.4 ETL vs ELT](QA-9.1.4-etl-vs-elt.md#topic-9-1-4)

## 9.1.3.5 Complete runnable example

```python file=replay_dispatch_window.py
from collections import Counter, defaultdict
from dataclasses import dataclass

WINDOW_END = 10
LIVE_CUTOFF = 15


@dataclass(frozen=True)
class Delivery:
    event_id: str
    site: str
    occurred: int
    arrived: int


DELIVERIES = (
    Delivery("e1", "A", 2, 3),
    Delivery("e2", "B", 4, 6),
    Delivery("e1", "A", 2, 8),
    Delivery("e3", "A", 7, 12),
)
VERY_LATE = Delivery("e5", "B", 9, 16)


def in_window(delivery):
    return 0 <= delivery.occurred < WINDOW_END


def batch_count(deliveries, cutoff):
    # Each retry carries the same event ID, site, and occurrence time.
    sites = {
        row.event_id: row.site
        for row in deliveries
        if in_window(row) and row.arrived < cutoff
    }
    return dict(sorted(Counter(sites.values()).items()))


def stream_updates(deliveries):
    schedule = defaultdict(list)
    for row in deliveries:
        schedule[row.arrived].append(row)

    counts = Counter()
    seen = set()
    updates = []
    reconcile = []
    for now in sorted(schedule.keys() | {WINDOW_END, LIVE_CUTOFF}):
        if now == WINDOW_END:
            updates.append((now, dict(sorted(counts.items()))))
        if now == LIVE_CUTOFF:
            seen.clear()
            counts.clear()

        for row in schedule[now]:
            if not in_window(row):
                continue
            if now >= LIVE_CUTOFF:
                reconcile.append(row.event_id)
                continue
            if row.event_id in seen:
                continue
            seen.add(row.event_id)
            counts[row.site] += 1
            if now >= WINDOW_END:
                updates.append((now, dict(sorted(counts.items()))))
    return updates, reconcile


def main():
    first_batch = batch_count(DELIVERIES, 10)
    next_batch = batch_count(DELIVERIES, 20)
    arrivals = (*DELIVERIES, VERY_LATE)
    updates, reconcile = stream_updates(arrivals)

    assert first_batch == {"A": 1, "B": 1}
    assert next_batch == {"A": 2, "B": 1}
    assert updates == [(10, first_batch), (12, next_batch)]
    assert reconcile == ["e5"]
    assert batch_count(arrivals, 20) == {"A": 2, "B": 2}

    print("Batches at 09:10 and 09:20:", first_batch, next_batch)
    print("Live updates:", updates)
    print("After live cutoff:", reconcile)
    print("Recount including e5:", batch_count(arrivals, 20))


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Beam Programming Guide, Watermarks and late data](https://beam.apache.org/documentation/programming-guide/#watermarks-and-late-data). Defines event time, processing time, and how watermark progress relates to late data.
- [Apache Beam Programming Guide, Triggers](https://beam.apache.org/documentation/programming-guide/#triggers). Explains when windowed results can be emitted and updated.
- [Python 3.13 collections.Counter](https://docs.python.org/3.13/library/collections.html#collections.Counter). Documents the counting mapping used in both paths.

Verified on: 2026-12-29
