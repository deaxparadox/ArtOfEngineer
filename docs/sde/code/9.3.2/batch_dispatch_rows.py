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
