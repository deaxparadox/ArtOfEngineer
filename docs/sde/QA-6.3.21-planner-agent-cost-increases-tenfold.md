<a id="topic-6-3-21"></a>
# 6.3.21 Planner agent makes cost 10x higher

Guide used to answer a policy question with one model call. A new planner, the step that decides which work to perform, reviews eight candidate passages in separate model calls before synthesis. The finance dashboard reports a tenfold jump for the rollout cohort. Question volume is steady. Ask which measure jumped and whether users got more useful answers.

## 6.3.21.1 Attribute cost to the run and to each decision

Compare cost per eligible question, cost per completed answer, and the completion rate. Join usage by run, step, provider model, and attempt. A **token** is a unit of text or other input used for model processing and billed under the provider's plan. Examine input, output, cache billing, and external tool charges separately. Compare the same request types before and after the launch. Rising traffic, longer prompts, repeated calls, and changed prices can all raise total spend for different reasons.

For this synthetic comparison, assume $2 per million input tokens and $8 per million output tokens. One call has 1,000 input and 250 output tokens and costs $0.004. A plan call, eight candidate reviews, and synthesis cost $0.040 under the same call sizes. The candidate reviews contribute $0.032. The plan itself costs $0.004. The branching decision dominates the billing even though the planner's own call is cheap.

## 6.3.21.2 Limit the work at the branching decision

Suspend this route for ordinary policy lookups and keep the supported simpler flow. For cases that need it, filter candidates before model review, cap the number of review calls, and enforce a run-level budget. Debit budget for actual usage and bound what can be reserved before another call begins, including parallel branches. Compare evaluated answer quality, latency, per-run cost, and completion rate for similarly difficult questions. Keep billed tokens from failed and retried runs in the total spend. [5.7.3](QA-5.7.3-cost.md#topic-5-7-3) develops the engineering cost ledger and denominators.

## 6.3.21.3 Reproduce the bill with an explicit unit

Use Python 3.13 and run `python code/6.3.21/planner_cost_ledger.py` from `docs/sde`. One microdollar is a millionth of a dollar, so the assumed prices become 2 and 8 microdollars per token. The `Usage` record labels each call with a run and step. The counter adds that call's charges to the matching pair. Eight reviews at 4,000 microdollars each create a 32,000-microdollar entry for the expanded run's review step. A second aggregation adds the step charges per run. The script verifies the tenfold increase and the share attributed to review. Prices and usage are illustrative. The model excludes cache discounts, tool charges, and provider billing reconciliation. [planner_cost_ledger.py](code/6.3.21/planner_cost_ledger.py)

```python file=planner_cost_ledger.py
"""Attribute illustrative model charges to workflow runs and steps."""

from collections import Counter
from dataclasses import dataclass

INPUT_MICRODOLLARS = 2
OUTPUT_MICRODOLLARS = 8


@dataclass(frozen=True)
class Usage:
    run: str
    step: str
    input_tokens: int
    output_tokens: int


def charge_by_run_and_step(calls: list[Usage]) -> Counter[tuple[str, str]]:
    charges: Counter[tuple[str, str]] = Counter()
    for call in calls:
        charge = call.input_tokens * INPUT_MICRODOLLARS
        charge += call.output_tokens * OUTPUT_MICRODOLLARS
        charges[call.run, call.step] += charge
    return charges


def main() -> None:
    calls = [
        Usage("baseline", "answer", 1000, 250),
        Usage("expanded", "plan", 1000, 250),
        *[Usage("expanded", "review candidate", 1000, 250) for _ in range(8)],
        Usage("expanded", "synthesize", 1000, 250),
        Usage("failed", "plan", 1000, 250),
        Usage("failed", "review candidate", 1000, 250),
    ]
    by_step = charge_by_run_and_step(calls)
    by_run: Counter[str] = Counter()
    for (run, _step), charge in by_step.items():
        by_run[run] += charge

    assert by_run == {"baseline": 4000, "expanded": 40_000, "failed": 8000}
    assert by_step["expanded", "review candidate"] == 32_000
    expanded_variant_spend = by_run["expanded"] + by_run["failed"]
    assert expanded_variant_spend == 48_000
    print(f"Expanded: {by_run['expanded'] // by_run['baseline']}x baseline modeled cost")
    print(f"Expanded variant: ${expanded_variant_spend / 1_000_000:.3f} per completed run")


if __name__ == "__main__":
    main()
```

## 6.3.21.4 Try it when the run fails after spending

One expanded run succeeds at $0.040. Another spends $0.008 and fails. What are cost per attempt and cost per completed answer for the expanded variant?

**Worked answer.** Total spend is $0.048. With two starts it is $0.024 per attempt. With one completion it is $0.048 per completed answer. Report the completion rate alongside either number.

## Sources

- OpenAI. Request count, input and output usage, and model choice as distinct cost levers. [Cost optimization](https://developers.openai.com/api/docs/guides/cost-optimization)
- OpenAI. Comparing workflow quality with task-specific datasets. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)

Verified on: 2026-12-28
