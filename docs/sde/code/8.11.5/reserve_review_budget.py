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
