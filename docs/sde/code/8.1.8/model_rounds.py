"""Compare modeled time and spend for Guide's synthetic read-only routes."""

from dataclasses import dataclass, replace
from decimal import Decimal


INPUT_RATE = Decimal("2")       # fictional dollars per million tokens
OUTPUT_RATE = Decimal("8")
TOOL_COST = Decimal("0.001")
LOOKUP_MS = 350
FINISH_MS = 40


@dataclass(frozen=True)
class ModelCall:
    input_tokens: int
    output_tokens: int
    queue_ms: int
    prefill_ms: int
    first_token_ms: int = 30
    extra_token_ms: int = 18

    def time_to_first_ms(self):
        return self.queue_ms + self.prefill_ms + self.first_token_ms

    def duration_ms(self):
        return self.time_to_first_ms() + (self.output_tokens - 1) * self.extra_token_ms

    def cost(self):
        return (self.input_tokens * INPUT_RATE + self.output_tokens * OUTPUT_RATE) / 1_000_000


def estimate(answer, planner=None):
    before_answer_ms = LOOKUP_MS
    cost = TOOL_COST + answer.cost()
    if planner is not None:
        before_answer_ms += planner.duration_ms()
        cost += planner.cost()
    first_text_ms = before_answer_ms + answer.time_to_first_ms()
    terminal_ms = before_answer_ms + answer.duration_ms() + FINISH_MS
    return first_text_ms, terminal_ms, cost


def main():
    planner = ModelCall(input_tokens=600, output_tokens=40, queue_ms=120, prefill_ms=100)
    direct_answer = ModelCall(input_tokens=1500, output_tokens=100, queue_ms=120, prefill_ms=180)
    planned_answer = replace(direct_answer, input_tokens=1800, prefill_ms=210)
    short_answer = replace(direct_answer, output_tokens=40)
    direct = estimate(direct_answer)
    planned = estimate(planned_answer, planner=planner)
    concise = estimate(short_answer)

    assert direct == (680, 2502, Decimal("0.00480"))
    assert planned == (1662, 3484, Decimal("0.00692"))
    assert concise == (680, 1422, Decimal("0.00432"))
    for route, result in (("Direct", direct), ("Planned", planned), ("Concise direct", concise)):
        first, terminal, cost = result
        print(f"{route}: first text {first} ms, terminal {terminal} ms, ${cost:.5f}")


if __name__ == "__main__":
    main()
