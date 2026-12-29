<a id="topic-8-12-9"></a>
# 8.12.9 Throughput vs latency and concurrency

Guide’s single-request timing looks acceptable. Then a shift change sends requests faster than one model slot can finish them. The kernel takes the same time per request in the toy calculation. What changes is how long each person waits for the kernel to start.

## 8.12.9.1 Keep the three measurements separate

**Concurrency** counts work in flight at the same time. **Throughput** counts completed work per interval, such as requests or generated tokens each second. **Latency** is the duration one request experiences. Time a request from arrival through queue, prefill, and any decode steps. For streaming, track time to first token and the intervals between output tokens. Tail latency, such as p95, describes the slower part of the distribution. When you report it, record the proportion of requests refused or timed out. A system that quickly refuses most callers can have a low percentile for the few it admits.

A worker may improve throughput by processing multiple requests together. A higher concurrency limit can also increase memory, waiting, and competition for compute. A scheduler can vary which requests share a decoding step as new ones enter and old ones finish. How much that helps depends on the mix of prompt lengths and output lengths and the engine’s cache and scheduling behavior.

## 8.12.9.2 Trace admission in an illustrative queue

Twenty requests arrive one every 25 ms, so the offered rate is 40 requests per second during the arrivals. A slot serves an admitted request in 40 ms. The example assumes a separate slot has exactly the same service time and that future finish times are known. A single busy slot can sustain at most 25 completions per second under those assumptions. Guide declines a request if the expected completion passes its 100 ms deadline.

The finish-time queue is sorted because every scheduled request takes the same service time. Remove finished work as each new request arrives. If many reservations are outstanding, the next request starts when the last wave frees a slot. Index `-workers` identifies the earliest finish among the last reservation for each occupied slot in this fixed-service model.

```python
start = arrival if len(finishes) < workers else finishes[-workers]
finish = start + service_ms
if finish > arrival + deadline_ms:
    refused += 1
    continue
```

Run [trace_inference_queue.py](code/8.12.9/trace_inference_queue.py) with Python 3.13. With one slot the first few admitted waits rise from 0 to 15, 30, 45, and 60 ms. The single-slot run admits 14 and refuses six. Two independent slots admit all 20 and remove waiting in this example.

```python file=trace_inference_queue.py
from collections import deque
from math import ceil
from statistics import median


def simulate(arrivals, workers, service_ms, deadline_ms):
    finishes = deque()
    waits, durations = [], []
    refused = 0

    for arrival in arrivals:
        while finishes and finishes[0] <= arrival:
            finishes.popleft()
        start = arrival if len(finishes) < workers else finishes[-workers]
        finish = start + service_ms
        if finish > arrival + deadline_ms:
            refused += 1
            continue
        waits.append(start - arrival)
        durations.append(finish - arrival)
        finishes.append(finish)

    return waits, durations, refused


def main():
    arrivals = [i * 25 for i in range(20)]
    for workers in (1, 2):
        waits, durations, refused = simulate(arrivals, workers, service_ms=40, deadline_ms=100)
        p95 = sorted(durations)[ceil(0.95 * len(durations)) - 1]
        print(f"slots={workers}: admitted={len(durations)}, refused={refused}, "
              f"median queue={median(waits):g} ms, p95 completion={p95} ms")
        if workers == 1:
            assert waits[:5] == [0, 15, 30, 45, 60]
            assert refused == 6
        else:
            assert set(waits) == {0} and refused == 0


if __name__ == "__main__":
    main()
```

These are simulated outcomes. Two slots on the same physical CPU or GPU can both slow down or exhaust memory. Evaluate an open-loop load test, where arrivals follow a schedule even while the service is slow. Report offered and completed rates, in-flight request or token budgets, queue delay, and latency by prompt and output length. Check both sustained traffic and bursts. A local model profile supplies service measurements to put beside the queue math.

## 8.12.9.3 Try measuring only completed requests

Guide reports p95 and drops all timed-out requests from its report. A new admission limit lowers the published p95. What else would you ask for?

**Worked answer.** Ask how many arrived, how many completed within their deadline, and how many were rejected or timed out. The latency of admitted work can legitimately improve when Guide avoids overload. Collapsing those outcomes hides what changed for callers.

## Sources

- Kwon et al., 2023, discuss memory, batching, and variable-length generation in LLM serving. [Efficient Memory Management with PagedAttention](https://arxiv.org/abs/2309.06180)
- AWS describes how retries and admission-related decisions affect struggling services. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

Verified on: 2026-12-29
