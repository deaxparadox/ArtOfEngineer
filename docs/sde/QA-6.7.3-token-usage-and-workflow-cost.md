<a id="topic-6-7-3"></a>
# 6.7.3 Measure input/output tokens per call and cost per workflow

Two people ask Guide about weekend access. One workflow produces a usable answer after a retry. The other ends without a useful answer. The usage dashboard shows a charge for both. To explain what one successful workflow actually costs, we need to account for the model work that each attempt consumed.

## 6.7.3.1 Start from a call receipt

A **token** is a unit of input or output the model processes. **Input tokens** include what the provider counted when rendering instructions, conversation history, tool definitions, and retrieved context. **Output tokens** cover generated work. For providers and models that count internal reasoning as output, visible answer length is only part of the quantity billed. In OpenAI's Responses API, `output_tokens_details.reasoning_tokens` describes a subset of `output_tokens`. Billing the subset again would count those tokens twice.

Guide's application records a workflow ID and an attempt ID before dispatch. One **workflow** is the eligible attempt at the user's task boundary. The same workflow can make a model call, retry it, and invoke separately priced tools. Attach what each provider reports to the attempt, including its model, service tier, usage detail, outcome, and provider correlation ID when present. A timeout or interruption can leave usage unknown. Capture a later receipt or reconcile with provider usage and billing instead of assigning that attempt zero cost.

## 6.7.3.2 Classify token counts before applying prices

For this exercise, use fictional US-dollar rates per million tokens: $2 ordinary input, $0.20 cached input, $2.50 cache writes with a shorter retention option, $5 writes with a longer option, and $8 output. The example follows the OpenAI prompt-cache convention in which reads, writes, and ordinary input are distinct parts of the input total. Use the meter reported by your provider and the rates in effect for that attempt.

| Workflow and call | Input total | Cached read | Short cache write | Output total | Modeled charge |
| --- | ---: | ---: | ---: | ---: | ---: |
| A, initial call that fails | 1,600 | 0 | 1,200 | 100 | $0.00460 |
| A, retry that succeeds | 2,000 | 1,200 | 0 | 200 | $0.00344 |
| B, call that produces unusable output | 1,000 | 0 | 0 | 50 | $0.00240 |

In A's first call, 400 input tokens are ordinary. Their cost in millionths of a dollar is `400 × 2 = 800`. The writes add `1,200 × 2.50 = 3,000`, and output adds `100 × 8 = 800`. Divide the sum by a million to get $0.00460. The retry's cached input is still in the 2,000-token total. Its 800 ordinary tokens and 1,200 cached tokens each get their own rate.

Suppose A also uses a search tool with a $0.001 charge. The whole A workflow costs $0.00904 and B costs $0.00240. Across the same two outcomes, spend per attempted workflow is $0.00572. Spend per useful completed workflow is $0.01144 because one result qualifies, and the cost numerator includes the work on both attempts. If neither result qualifies, report the spend and the zero successful count. The cost per success is undefined.

## 6.7.3.3 Reproduce the split and the workflow rollup

The partial fragment below starts from normalized usage, with two fields for the two possible write classes. Subtracting all billed read and write tokens leaves the ordinary input quantity. Reject a negative result rather than pricing an impossible breakdown.

```python
ordinary = usage.input_tokens - usage.cached_input - usage.write_30m - usage.write_12h
if ordinary < 0:
    raise ValueError("input breakdown exceeds total input")
```

The fixture charges each unique attempt once. Seeing `a2` twice with the same receipt does not add another $0.00344. A second charged try must have its own ID. Conflicting receipts for one ID fail the calculation so an inconsistent import does not silently change the price. Later, when B has a timeout row with no usage, the result preserves the known total and the unresolved attempt ID. A real system would join a dispatch ledger to receipts, distinguish updates from duplicate final records, and reconcile with any invoice adjustments. The fixture expects already normalized rows and already grouped tool charges.

Run `python code/6.7.3/workflow_usage.py` from `docs/sde` with Python 3.13 and the standard library. `Decimal` represents the stated decimal prices without introducing binary floating-point error. The example prices synthetic receipts. It exercises neither tokenization nor provider billing.

Runnable file [workflow_usage.py](code/6.7.3/workflow_usage.py).

```python file=workflow_usage.py
"""Price normalized usage and retain missing receipts in a Guide cost report."""
from dataclasses import dataclass, replace
from decimal import Decimal as D


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    cached_input: int
    write_30m: int
    write_12h: int
    output_tokens: int


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    workflow_id: str
    usage: Usage | None


def model_charge(usage):
    counts = (usage.input_tokens, usage.cached_input, usage.write_30m,
              usage.write_12h, usage.output_tokens)
    if any(type(value) is not int or value < 0 for value in counts):
        raise ValueError("token counts must be nonnegative integers")

    ordinary = usage.input_tokens - usage.cached_input - usage.write_30m - usage.write_12h
    if ordinary < 0:
        raise ValueError("input breakdown exceeds total input")
    return (
        ordinary * D("2") + usage.cached_input * D("0.20")
        + usage.write_30m * D("2.50") + usage.write_12h * D("5")
        + usage.output_tokens * D("8")
    ) / 1_000_000


def known_spend(outcomes, attempts, tool_charges):
    if tool_charges.keys() - outcomes.keys():
        raise ValueError("tool charge has no workflow")
    totals = {key: tool_charges.get(key, D(0)) for key in outcomes}
    seen = {}
    missing = set()
    for attempt in attempts:
        earlier = seen.get(attempt.attempt_id)
        if earlier is not None:
            if earlier != attempt:
                raise ValueError("conflicting records for one attempt")
            continue
        seen[attempt.attempt_id] = attempt
        if attempt.workflow_id not in totals:
            raise ValueError("attempt has no workflow")
        if attempt.usage is None:
            missing.add(attempt.attempt_id)
        else:
            totals[attempt.workflow_id] += model_charge(attempt.usage)
    return totals, missing


def main():
    a1 = Attempt("a1", "A", Usage(1600, 0, 1200, 0, 100))
    a2 = Attempt("a2", "A", Usage(2000, 1200, 0, 0, 200))
    b1 = Attempt("b1", "B", Usage(1000, 0, 0, 0, 50))
    outcomes = {"A": True, "B": False}
    tools = {"A": D("0.001")}
    totals, missing = known_spend(outcomes, (a1, a2, b1, a2), tools)
    assert totals == {"A": D("0.00904"), "B": D("0.00240")}
    assert not missing
    total = sum(totals.values())
    assert total / len(outcomes) == D("0.00572")
    assert total / sum(outcomes.values()) == D("0.01144")

    b2 = Attempt("b2", "B", None)
    partial, missing = known_spend(outcomes, (a1, a2, b1, b2), tools)
    assert partial == totals and missing == {"b2"}

    try:
        model_charge(Usage(100, 80, 40, 0, 0))
    except ValueError:
        pass
    else:
        raise AssertionError("accepted overlapping or inconsistent token counts")
    try:
        known_spend(outcomes, (a1, replace(a1, workflow_id="B")), tools)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted conflicting usage for the same attempt")
    print("Known spend $0.01144. Retried work, duplicate receipts, and missing usage checked.")


if __name__ == "__main__":
    main()
```

## 6.7.3.4 Try it when only the subset changes

Another service revision removes 100 visible output tokens from each successful attempt. It uses 100 more reasoning tokens on each of those same attempts. Assuming the same overall output count and rate, what does the ledger show?

**Worked answer.** Output cost is unchanged under the stated meter. The visible reply is shorter, but the provider reports the same total generated quantity. Recheck correctness and elapsed time before giving the change credit. [6.7.4](QA-6.7.4-prompt-caching.md#topic-6-7-4) shows how to reduce some input processing even while the prompt remains the same length.

## Sources

- [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) documents usage fields and the separate categories for ordinary, cached-read, and cache-write input.
- [OpenAI Reasoning Models](https://developers.openai.com/api/docs/guides/reasoning) shows the output and reasoning token breakdown and explains how reasoning is billed.
- [OpenAI API Overview](https://developers.openai.com/api/reference/overview) describes provider request identifiers and debugging records.
- [Microsoft Learn, Unit Economics](https://learn.microsoft.com/en-us/cloud-computing/finops/framework/quantify/unit-economics) connects cost allocation with units of product work.

Verified on: 2026-12-28
