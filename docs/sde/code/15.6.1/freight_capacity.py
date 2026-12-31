"""Measure the Acme invoice pipeline against synthetic wait-bound dependencies."""
import argparse
import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
import json
from math import ceil
import platform
import resource
from time import process_time


DEADLINE_MS = 200
WORKERS = 32
QUEUE_LIMIT = 32
VERIFY_SLOTS = 3
RENDER_SLOTS = 4
# Illustrative prices in millionths of a dollar per dependency call.
VERIFY_PRICE = 100
RENDER_PRICE = 400
SMALL_INVOICE = (10_000, 3_800)
LARGE_INVOICE = (13_000, 6_000, 3_100, 1_700)


@dataclass(frozen=True)
class Job:
    intended: float
    admitted: float
    large: bool

    @property
    def expected(self):
        return 23_800 if self.large else 13_800


@dataclass(frozen=True)
class Outcome:
    job: Job
    started: float
    ended: float
    amount: int

    @property
    def latency_ms(self):
        return (self.ended - self.job.intended) * 1000


def percentile(values, p):
    """Nearest-rank percentile for a nonempty list."""
    ordered = sorted(values)
    return ordered[ceil(p * len(ordered)) - 1]


class Stage:
    def __init__(self, slots):
        self.slots = slots
        self.permits = asyncio.Semaphore(slots)
        self.waits = []
        self.holds = []

    @asynccontextmanager
    async def reserve(self, now):
        entered = now()
        async with self.permits:
            started = now()
            self.waits.append((started - entered) * 1000)
            try:
                yield
            finally:
                self.holds.append((started, now()))

    def summary(self, start, stop):
        occupied = sum(max(0, min(end, stop) - max(begin, start))
                       for begin, end in self.holds)
        return {
            "busy_pct": round(100 * occupied / (self.slots * (stop - start)), 1),
            "wait_p95_ms": distribution(self.waits, .95),
            "hold_mean_ms": round(1000 * sum(end - begin for begin, end in self.holds)
                                  / max(1, len(self.holds)), 2),
        }


def distribution(values, p):
    return round(percentile(values, p), 2) if values else None


async def run_window(mode, rate, seconds, verify_ms):
    now = asyncio.get_running_loop().time
    queue = asyncio.Queue(maxsize=QUEUE_LIMIT)
    verifier, renderer = Stage(VERIFY_SLOTS), Stage(RENDER_SLOTS)
    completed = []
    rejected = []
    schedule_lag = []
    queue_peak = 0

    async def verify():
        async with verifier.reserve(now):
            await asyncio.sleep(verify_ms / 1000)

    async def render(large):
        await asyncio.sleep(.030 if large else .010)
        return sum(LARGE_INVOICE if large else SMALL_INVOICE)

    async def worker():
        while True:
            job = await queue.get()
            started = now()
            try:
                if mode == "baseline":
                    async with renderer.reserve(now):
                        await verify()
                        amount = await render(job.large)
                else:
                    await verify()
                    async with renderer.reserve(now):
                        amount = await render(job.large)
                completed.append(Outcome(job, started, now(), amount))
            finally:
                queue.task_done()

    workers = [asyncio.create_task(worker()) for _ in range(WORKERS)]
    count = rate * seconds
    start = now()
    stop = start + seconds
    cpu_start = process_time()
    try:
        for number in range(count):
            intended = start + number / rate
            await asyncio.sleep(max(0, intended - now()))
            arrived = now()
            schedule_lag.append((arrived - intended) * 1000)
            job = Job(intended, arrived, large=(number % 4 == 3))
            try:
                queue.put_nowait(job)
                queue_peak = max(queue_peak, queue.qsize())
            except asyncio.QueueFull:
                rejected.append((now() - intended) * 1000)
        await asyncio.sleep(max(0, stop - now()))
        await asyncio.wait_for(queue.join(), timeout=20)
    finally:
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
    cpu_seconds = process_time() - cpu_start

    good = sum(result.amount == result.job.expected for result in completed)
    on_time_correct = sum(result.latency_ms <= DEADLINE_MS
                          and result.amount == result.job.expected for result in completed)
    completed_in_window = sum(result.ended <= stop for result in completed)
    price = (len(verifier.holds) * VERIFY_PRICE + len(renderer.holds) * RENDER_PRICE)
    assert len(completed) + len(rejected) == count
    assert len(verifier.holds) == len(renderer.holds) == len(completed)
    assert queue_peak <= QUEUE_LIMIT
    return {
        "mode": mode,
        "offered_per_s": rate,
        "seconds": seconds,
        "verify_ms": verify_ms,
        "offered": count,
        "completed_after_drain": len(completed),
        "completed_per_s_in_window": round(completed_in_window / seconds, 2),
        "rejected": len(rejected),
        "rejected_pct": round(100 * len(rejected) / count, 2),
        "rejected_p95_ms": distribution(rejected, .95),
        "success_p95_ms": distribution([r.latency_ms for r in completed], .95),
        "success_p99_ms": distribution([r.latency_ms for r in completed], .99),
        "scheduler_lag_p99_ms": distribution(schedule_lag, .99),
        "queue_wait_p95_ms": distribution([(r.started - r.job.admitted) * 1000
                                          for r in completed], .95),
        "queue_peak": queue_peak,
        "verifier": verifier.summary(start, stop),
        "renderer": renderer.summary(start, stop),
        "correct": good,
        "on_time_correct": on_time_correct,
        "on_time_correct_pct_of_offered": round(100 * on_time_correct / count, 2),
        "cpu_seconds_with_drain": round(cpu_seconds, 4),
        "peak_rss_kib_process": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "modeled_usd_per_correct_with_drain": round(price / good / 1_000_000, 6) if good else None,
        "modeled_usd_per_on_time_correct": (round(price / on_time_correct / 1_000_000, 6)
                                            if on_time_correct else None),
    }


async def measure(args):
    await run_window(args.mode, rate=40, seconds=1, verify_ms=args.verify_ms)
    results = await run_window(args.mode, rate=args.rate, seconds=args.seconds,
                               verify_ms=args.verify_ms)
    results["python"] = platform.python_version()
    results["platform"] = platform.platform()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("baseline", "split"))
    parser.add_argument("--rate", type=int, default=125)
    parser.add_argument("--seconds", type=int, default=6)
    parser.add_argument("--verify-ms", type=int, default=20)
    args = parser.parse_args()
    if min(args.rate, args.seconds, args.verify_ms) < 1:
        parser.error("rate, seconds and verifier duration must be positive")
    print(json.dumps(asyncio.run(measure(args)), sort_keys=True))
