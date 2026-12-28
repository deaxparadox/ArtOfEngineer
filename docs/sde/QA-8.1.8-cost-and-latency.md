<a id="topic-8-1-8"></a>
# 8.1.8 Cost and latency

Guide now supports a policy lookup and an optional draft tool. The team ships the same planning step for every request. Soon a contractor who only asks “Who approves Saturday access?” waits for a hidden planning round before the lookup even starts. They get the same answer as before. The team needs to determine what that extra round buys on an ordinary read-only question and when it could be worth keeping.

## 8.1.8.1 Find where the waiting happens

A typical decoder serving path first waits for capacity, then processes the supplied input tokens. **Prefill** is the work of processing the input prefix and preparing the state used to begin generation. **Decoding** extends that prefix with output tokens. In ordinary autoregressive decoding, each next-token decision depends on the tokens generated so far. A server can batch independent work across requests, and some engines use other techniques to accelerate a sequence. An individual request still depends on the model's available capacity, the amount of relevant model work, and the order of system operations.

For an API call that streams text, **time to first token** (TTFT) is often measured from dispatch to the first visible text event. One event can carry several tokens, so record the actual telemetry boundary. In Guide, the user's time to first text also includes retrieval and any earlier planning or tool rounds. **End-to-end latency** runs from the user starting the task through the terminal result, including retries and the display or validation step relevant to the product. Record both. A timely first sentence can be followed by a slow or missing completion. Conversely, a schema-consuming client may have to wait until the whole object arrives and passes validation before displaying cards.

The two read-only routes in the exercise have the same authorized policy lookup. The direct route already knows the site and route from trusted application state. The planned route spends a model round deciding how to call that lookup, then adds the planning context to the final call. This creates a **critical path**, the chain of operations whose completion determines when the user can get a result. An operation that depends on the policy read must wait for it. Cutting a genuinely independent wait or running it in parallel can shorten the path. Starting a draft tool before policy verification would change the workflow's guarantees.

```text
Direct:  lookup -> answer -> validate and show completion
Planned: planner -> lookup -> answer -> validate and show
```

## 8.1.8.2 Put the token and time budgets on the same request

Use fictional rates of $2 per million input tokens and $8 per million generated tokens. Both routes pay $0.001 for the lookup. The direct model call uses 1,500 input tokens and 100 output tokens, costing `$0.00300 + $0.00080`. Add the lookup to get `$0.00480`. The planner uses 600 input and 40 generated tokens, adding `$0.00152`. Its final answer call now receives 1,800 input tokens, so that call costs `$0.00360 + $0.00080`. Together with the lookup, this gives `$0.00692`. A response's visible text may account for only some billed generation on deployed models. Use the provider's usage fields and applicable rates, including actual cache categories. [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3) develops the receipt accounting, including failed attempts and retries.

Next assign times for one synthetic request. Lookup takes 350 milliseconds. The direct final call queues for 120, prefills for 180, and takes another 30 to produce the first visible token. The user sees the start at `350 + 120 + 180 + 30 = 680` milliseconds. The 99 remaining tokens add `99 × 18 = 1,782` milliseconds, and finishing adds 40. This puts the terminal result at 2,502 milliseconds. The earlier planning call in the other route costs 952 milliseconds from its own queue through its last generated token. The final call also takes 30 milliseconds longer to prefill in the fixture. The modeled user wait therefore increases by 982 milliseconds at both the first and terminal boundaries.

Those stage durations are inputs to a simple comparison. Real prefill and decode times depend on context, hardware, scheduling, cache reuse, and concurrent load. A prompt cache can skip eligible prefix work under specific serving rules. A shorter generation can reduce later decoding while leaving lookup, queueing, and much of prefill in place. To diagnose a change, collect individual task traces with model and tool timing, and compute latency percentiles over complete comparable requests. Adding each stage's p95 does not in general give the end-to-end p95 because the slowest stage instances can occur in different requests. [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) shows how to compute and interpret the percentile at the chosen boundary.

## 8.1.8.3 Run the comparison before choosing an optimization

Each `ModelCall` stores the two token counts and its timing assumptions. `time_to_first_ms` includes queueing and prefill. `duration_ms` starts from that first token and adds time for the other generated tokens. Subtracting one is how the model avoids charging for the first token's duration a second time. The planner's first generated token is invisible to the user in this fixture, so the full planner duration comes before any answer text. In the following partial fragment, `planner` is either absent or an explicitly modeled extra call.

```python
if planner is not None:
    before_answer_ms += planner.duration_ms()
    cost += planner.cost()
```

Run `python code/8.1.8/model_rounds.py` with Python 3.13. The calculation uses `Decimal` for the fictional rates. It assumes at least one generated token per call, sequential steps, and one billed lookup. This example totals model and lookup charges. The broader service budget belongs in the accounting from [6.11.1](QA-6.11.1-account-for-the-full-workflow-cost.md#topic-6-11-1). [model_rounds.py](code/8.1.8/model_rounds.py)

```python file=model_rounds.py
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
```

| Synthetic route | First user text | Terminal result | Model calls plus lookup |
| --- | ---: | ---: | ---: |
| Direct | 680 ms | 2,502 ms | $0.00480 |
| Planned | 1,662 ms | 3,484 ms | $0.00692 |
| Direct, 40 output tokens | 680 ms | 1,422 ms | $0.00432 |

The run reproduced the estimates. The shorter answer saves 60 token steps and $0.00048 in the fixture. It leaves the first-text prediction at 680 milliseconds because everything through the first token is held fixed. Test the same change on cases with both badge duration and Saturday approver before treating it as a saving. An answer that consistently fits its budget by dropping the second fact would worsen the cost per successful task. Use the quality and tail-latency report from [6.11.2](QA-6.11.2-cost-per-successful-task.md#topic-6-11-2) alongside the resource totals.

## 8.1.8.4 Try it when a shorter answer is the wrong lever

Guide prices the direct and planned routes as above. The incident traces show users waiting several seconds for a policy lookup before any model call starts. Which change would you investigate first, and how would you verify it?

**Worked answer.** Investigate the lookup path and its queueing first because both routes wait for it before generating text. Compare whole-request traces and review the responses on the same scope and evidence requirements. A shorter answer reduces later decoding work under the exercise's assumptions. It gives the contractor less help with the wait that occurs before the answer starts. Preserve the distinction between a correct result that arrives late and a quick result that skips needed evidence.

The LLM call sits inside a software workflow with promises the user can observe. Model and tool choices are worth keeping when their measured cost and waiting time buy a better verified outcome.

## Sources

- [Latency optimization](https://developers.openai.com/api/docs/guides/latency-optimization). Distinguishes time to first text from end-to-end latency and discusses token volume, cache use, and sequential request costs.
- [Optimization and Tuning, Chunked Prefill](https://docs.vllm.ai/en/stable/configuration/optimization/#chunked-prefill). Describes prefill and decoding work and how scheduling can affect timing in vLLM.
- [Model pricing](https://developers.openai.com/api/docs/pricing). Documents separate input, cached input, output, and tool pricing categories. This lesson's numerical rates are fictional.

Verified on: 2026-12-28
