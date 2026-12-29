<a id="topic-8-11-5"></a>
# 8.11.5 Time, step, and token budgets

Guide retrieves W10, asks a model to write the review proposal, and gets a timeout. A replacement worker restarts the run. If it restores the original time and token allowances, several failures can multiply how much time and money the caller spends. The run needs a ledger that outlives each worker’s attempt.

## 8.11.5.1 Reserve before starting work

A **deadline** is the latest time at which an operation may finish within its budget. The run’s durable deadline is shared across attempts. On a live system, store a deadline on an agreed clock, compute remaining time when a worker claims the run, and use a local monotonic clock for elapsed-time measurements. Set a downstream timeout within the remaining time and leave room for the final response or state write. An interactive work deadline may differ from the expiry for a human approval.

A **step budget** bounds scheduled work, so a run with many cheap reads cannot loop indefinitely. A **token budget** bounds the language model input and output Guide is prepared to spend. Before calling the model, reserve a bound based on its documented token accounting and configured output limit. If the next work would overspend, stop dispatching and surface a bounded partial result or a controlled failure. Read-only retries still consume steps and time.

## 8.11.5.2 Carry the ledger through retries

The sample starts with 3 steps, 300 tokens, and a deadline at 1,000 ms on an illustrative shared clock. A retrieval step uses zero model tokens. The first model attempt reserves 200 tokens, leaving 100. It returns usage of 130, so settling refunds 70. The excerpt makes one debit when admitting an attempt.

```python
self.attempts[attempt] = tokens
self.remaining_steps -= 1
self.remaining_tokens -= tokens
```

A repeated delivery of `model-1` is recognized by ID. An actual retry needs a new attempt ID. From 650 ms, a 400 ms timeout exceeds the deadline, and 180 tokens exceeds the 170 left. A 300 ms retry with 160 tokens fits. The reply is missing, so the initial reservation stays charged in this lab. Guide finishes with 10 tokens and no dispatch steps left.

The runnable [reserve_review_budget.py](code/8.11.5/reserve_review_budget.py) uses Python 3.13. It models serialized ledger events with a supplied clock. A production ledger needs one atomic reservation for competing workers, idempotent usage settlement, and a way to associate any authoritative usage that arrives later. Token provider accounting can differ by model and endpoint. If observed usage is higher than the reserved estimate, charge the observation and stop further billable work when the remaining allowance goes negative.

```python file=reserve_review_budget.py
from dataclasses import dataclass, field


@dataclass
class Budget:
    deadline_ms: int
    remaining_steps: int
    remaining_tokens: int
    attempts: dict[str, int] = field(default_factory=dict)
    settled: set[str] = field(default_factory=set)

    def reserve(self, attempt, now_ms, timeout_ms, tokens):
        if timeout_ms <= 0 or tokens < 0:
            raise ValueError("invalid reservation")
        if attempt in self.attempts:
            return "duplicate"
        if now_ms + timeout_ms > self.deadline_ms:
            return "time_limit"
        if self.remaining_steps == 0:
            return "step_limit"
        if tokens > self.remaining_tokens:
            return "token_limit"
        self.attempts[attempt] = tokens
        self.remaining_steps -= 1
        self.remaining_tokens -= tokens
        return "reserved"

    def settle(self, attempt, actual_tokens):
        reserved = self.attempts[attempt]
        if actual_tokens is not None and actual_tokens < 0:
            raise ValueError("negative usage")
        if attempt in self.settled:
            return
        self.settled.add(attempt)
        if actual_tokens is not None:
            self.remaining_tokens += reserved - actual_tokens


def main():
    budget = Budget(deadline_ms=1_000, remaining_steps=3, remaining_tokens=300)
    assert budget.reserve("read-1", 100, 200, 0) == "reserved"
    assert budget.reserve("model-1", 350, 300, 200) == "reserved"
    budget.settle("model-1", 130)
    budget.settle("model-1", 130)
    assert budget.remaining_tokens == 170
    assert budget.reserve("model-1", 650, 100, 160) == "duplicate"
    assert budget.reserve("model-2", 650, 400, 160) == "time_limit"
    assert budget.reserve("model-2", 650, 300, 180) == "token_limit"
    assert budget.reserve("model-2", 650, 300, 160) == "reserved"
    assert budget.reserve("read-2", 950, 50, 0) == "step_limit"
    budget.settle("model-2", None)
    assert budget.remaining_tokens == 10

    print("remaining steps:", budget.remaining_steps)
    print("remaining token budget after uncertain attempt:", budget.remaining_tokens)


if __name__ == "__main__":
    main()
```

## 8.11.5.3 Try two branches with the last tokens

Two branches each want to reserve 100 tokens and only 170 remain. They both read the same ledger snapshot. What goes wrong if each updates its own copy?

**Worked answer.** They may start 200 tokens of work. Atomically reserve against the shared balance, or allocate separate branch budgets that sum to at most 170 before launching them. Budget admission answers whether Guide can afford a call. A tool contract answers whether the proposed call makes sense in the first place.

## Sources

- AWS explains deadline and timeout choices and how retries can amplify load. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- Python 3.13 documents a monotonic clock for elapsed-time calculations. [time.monotonic](https://docs.python.org/3.13/library/time.html#time.monotonic)

Verified on: 2026-12-29
