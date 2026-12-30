<a id="topic-9-3-2"></a>
# 9.3.2 Generators

Acme can now calculate a shift's report from a single export. The same worker also needs to process a month of dispatches. Its first attempt reads every row into a Python list before computing the report. That requires memory for every event, even though the report itself holds only a few values for each site. What happens if the worker asks for each row only when it needs one?

## 9.3.2.1 Let the reader pause after one row

An **iterator** delivers values one at a time when the caller requests them. A **generator** is one way to implement an iterator. Calling a function that contains `yield` creates a generator without executing its body. Each call to `next` runs until the next `yield`, which hands a value to the caller and suspends the frame so its variables and position survive. On the following pull, it resumes where it paused. See [2.1.5 Iterators and generators](QA-2.1.5-iterators-and-generators.md#topic-2-1-5).

Acme's input has already passed the site mapping from [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1). It contains validated events `e1`, `e2`, `e3`, and `e8`. The worker needs site and wait only. `csv.DictReader` takes an iterable of text lines and exposes each parsed CSV record as a dictionary keyed by the header. A CSV record may span several physical lines when a quoted field contains a line break.

```python
def dispatch_rows(lines):
    for row in csv.DictReader(lines):
        wait = row["wait_minutes"]
        yield row["site"], None if wait == "" else int(wait)
```

The first pull causes the reader to inspect the header and `e1`. It sees the text `"2"`, converts it to integer 2, and yields `("A", 2)`. At that point the function is suspended, and there has been no request for `e2`. The caller can start processing A's first arrival as soon as it receives that tuple. When the loop reaches `e8`, the empty field becomes `None`, independent of the valid zero-minute wait that would come from the text `"0"`.

## 9.3.2.2 Request a manageable number of rows

If Acme sends rows to another system or computes on arrays, batching can amortize the overhead of each request or calculation. `itertools.batched` pulls items from an iterable into fixed-size tuples. Its final batch can be shorter by default, and the iterator ends once the upstream input ends.

```python
rows = dispatch_rows(lines)
batches = batched(rows, 3)
first = next(batches)
```

In the runnable example, constructing `rows` and `batches` consumes zero lines. Requesting `first` consumes the header and three single-line records. The first batch contains `(("A", 2), ("B", 12), ("A", 6))`. The next batch contains only `(("B", None),)` because the source ends there. These observations count logical pulls of physical lines from the test stream. An underlying file or network connection may independently buffer a larger number of bytes.

```text
CSV lines -> parsed row -> tuple of up to 3 dispatches
                                      |
                                      v
                             update per-site totals
```

The caller pulls the next batch only after processing the last one. A slow consumer therefore slows this pull-based pipeline. With a separate producer, such as another task reading a network feed into a queue, the queue needs an explicit bound or flow control to get the same effect.

## 9.3.2.3 Keep only the state required by the question

The accumulator in the full example stores the dispatch count, observed wait count, and total wait for each site. This is the `SiteTotals.add` method. `self` refers to the totals for the row's site.

```python
def add(self, wait):
    self.dispatches += 1
    if wait is not None:
        self.observed_waits += 1
        self.total_wait += wait
```

B leaves the first batch with one departure, one measurement, and 12 total wait minutes. After the last batch it has two departures, still one measurement, and still 12 total wait minutes. A ends with two departures, two measurements, and 8 total wait minutes. Dividing each total by its observation count matches the pandas report.

With a file iterator, the worker can retain just a batch, the reader's current buffers, and one accumulator per site. The batch size bounds the number of rows held for one batch. A single large field can still take significant memory, and the number of encountered sites determines the size of the totals. A `set` of every dispatch ID for global deduplication can grow with the whole input. An exact sort also has to account for every record, often by using disk or an engine that can manage more data than fits in memory. Writing a generator only controls when a producer makes its next item available.

Run [batch_dispatch_rows.py](code/9.3.2/batch_dispatch_rows.py) with `python code/9.3.2/batch_dispatch_rows.py`. It was tested with Python 3.13.11 and uses only the standard library. Its `StringIO` fixture is already in memory, and the test measures line consumption and results. For a real file, open it with `encoding="utf-8", newline=""` and consume the generator inside the file's `with` block. A generator holds the iteration's position. Once it reaches the end, a new pass requires a new iterator over a reopened or explicitly rewound source.

## 9.3.2.4 Try it yourself

A developer adds a preview step before running the report. They call `next(batches)` and print what they received, then pass the remaining `batches` into the aggregation. Which counts do they get? How can the same preview and report share one pass?

<details>
<summary>Worked answer</summary>

The preview has already consumed all three records from the first batch. The aggregation sees only `("B", None)`, so it reports one B dispatch with no observed mean, and no A dispatches. Add the previewed batch to the totals before processing the rest. Alternatively, open the file again for the full report. The preview changes the iterator's position, even though it never changes the source file.

</details>

The worker can now choose how many records to hold at a time. The stored format determines how much of a file it has to decode to obtain those records. [9.3.3 CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3)

## 9.3.2.5 Complete runnable example

```python file=batch_dispatch_rows.py
import csv
from dataclasses import dataclass
from io import StringIO
from itertools import batched

EXPORT = """event_id,site,occurred_minute,wait_minutes
e1,A,2,2
e2,B,4,12
e3,A,7,6
e8,B,9,
"""


@dataclass
class SiteTotals:
    dispatches: int = 0
    observed_waits: int = 0
    total_wait: int = 0

    def add(self, wait):
        self.dispatches += 1
        if wait is not None:
            self.observed_waits += 1
            self.total_wait += wait

    def mean_wait(self):
        if self.observed_waits:
            return self.total_wait / self.observed_waits
        return None


def dispatch_rows(lines):
    for row in csv.DictReader(lines):
        wait = row["wait_minutes"]
        yield row["site"], None if wait == "" else int(wait)


def add_batch(totals, batch):
    for site, wait in batch:
        if site not in totals:
            totals[site] = SiteTotals()
        totals[site].add(wait)


def main():
    lines_pulled = 0

    def count_lines(source):
        nonlocal lines_pulled
        for line in source:
            lines_pulled += 1
            yield line

    totals = {}
    with StringIO(EXPORT) as source:
        rows = dispatch_rows(count_lines(source))
        batches = batched(rows, 3)
        assert lines_pulled == 0

        first = next(batches)
        assert first == (("A", 2), ("B", 12), ("A", 6))
        assert lines_pulled == 4  # Header and three records.
        add_batch(totals, first)
        print("First batch:", first, "| physical lines read:", lines_pulled)

        for batch in batches:
            assert batch == (("B", None),)
            add_batch(totals, batch)
            print("Short final batch:", batch)

        assert next(rows, None) is None
        assert lines_pulled == 5

    assert totals == {"A": SiteTotals(2, 2, 8), "B": SiteTotals(2, 1, 12)}
    print("Dispatches and mean waits:", {
        site: (total.dispatches, total.mean_wait()) for site, total in totals.items()
    })


if __name__ == "__main__":
    main()
```

## Sources

- [Python 3.13 Language Reference, Yield expressions](https://docs.python.org/3.13/reference/expressions.html#yield-expressions). Describes generator creation, execution on the first pull, suspension, and resumption.
- [Python 3.13 itertools.batched](https://docs.python.org/3.13/library/itertools.html#itertools.batched). Documents lazy batch construction and the shorter final batch.
- [Python 3.13 csv, DictReader](https://docs.python.org/3.13/library/csv.html#csv.DictReader). Describes header-based records and the file-opening guidance for the CSV module.

Verified on: 2026-12-30
