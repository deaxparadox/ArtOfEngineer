import json
from statistics import median
from time import process_time


summary = {"invoice": "F-1042", "total_cents": 13_800, "evidence": "p1-current"}
details = dict(summary, previews=[{"page": n, "body": "x" * 1024} for n in range(64)])


def measure(payload, repetitions=80):
    batch_times = []
    for _ in range(3):
        start = process_time()
        for _ in range(repetitions):
            encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        batch_times.append((process_time() - start) * 1000 / repetitions)
    assert json.loads(encoded) == payload
    return len(encoded), median(batch_times)


for name, payload in (("summary", summary), ("details", details)):
    length, cpu_ms = measure(payload)
    print(f"{name}: {length} bytes, {cpu_ms:.4f} CPU ms per encoding")
