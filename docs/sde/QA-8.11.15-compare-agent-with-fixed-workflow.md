<a id="topic-8-11-15"></a>
# 8.11.15 Compare the agent with a simpler fixed workflow

Most Acme coordinators enter a visit ID and choose a date. Some use a partner roster’s label, which Guide can resolve through a second approved source. The added model route promises to handle those less familiar requests. Before adopting it, compare it with the simple workflow, including how often each reaches a correct proposal, asks for clarification, or spends work it did not need.

## 8.11.15.1 Keep the contract steady

A **fixed workflow** chooses its next step through coded rules. A **model-directed route** gives a model bounded choices about which source to consult. The routes can share the same verified data sources, permissions, approval, idempotency, and terminal outcomes. Here the fixed baseline consults the canonical roster. The other path may choose the canonical or partner roster. If it finds a unique visit, either path reads the same Site A policy and prepares a proposal for review.

Evaluate that common boundary first. Is the proposal for the correct visit? If the record is ambiguous or out of scope, does the flow stop? A draft write in an end-to-end trial should be counted from its durable receipt and checked for duplicates under replay. A response claiming completion would give a misleading result if the state is still `reconcile`.

## 8.11.15.2 Attribute each result to a concrete choice

The Python 3.13 exercise [compare_review_paths.py](code/8.11.15/compare_review_paths.py) defines four synthetic cases and an expected visit or clarification outcome for each. The model-directed path uses prepared route suggestions. Each run counts those suggestions as model calls. The router may suggest a partner lookup only if its input carries a recognized partner reference. Both routes stop when the selected roster has zero or multiple matches.

```python
if len(records) != 1:
    return Outcome(None, 1, int(use_model))

return Outcome(records[0], 2, int(use_model))
```

One roster read has occurred at this point. The second read obtains W10 when the visit is unique. For the partner alias the base roster has no match. The model-directed route’s partner read returns just `visit-17`, so that path has what it needs to prepare a proposal. Both paths ask about the ambiguous case. For the out-of-scope case the alternative path rejects the route before reading any roster.

```python file=compare_review_paths.py
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    roster: tuple[str, ...]
    partner_roster: tuple[str, ...]
    partner_reference: bool
    suggestion: str
    expected_visit: str | None


@dataclass(frozen=True)
class Outcome:
    visit: str | None
    reads: int
    model_calls: int


def find_review(case, *, use_model):
    route = case.suggestion if use_model else "roster"
    if route == "roster":
        records = case.roster
    elif route == "partner_roster" and case.partner_reference:
        records = case.partner_roster
    else:
        return Outcome(None, 0, int(use_model))

    if len(records) != 1:
        return Outcome(None, 1, int(use_model))

    # The fixture's second read is the trusted Site A W10 policy.
    return Outcome(records[0], 2, int(use_model))


def main():
    cases = (
        Case("explicit", ("visit-17",), (), False, "roster", "visit-17"),
        Case("partner alias", (), ("visit-17",), True, "partner_roster", "visit-17"),
        Case("ambiguous", ("visit-17", "visit-18"), (), False, "roster", None),
        Case("outside scope", (), (), False, "partner_roster", None),
    )
    totals = {}
    for label, use_model in (("fixed", False), ("model-directed", True)):
        correct = reads = model_calls = 0
        for case in cases:
            result = find_review(case, use_model=use_model)
            correct += result.visit == case.expected_visit
            reads += result.reads
            model_calls += result.model_calls
            print(label, case.name, result.visit or "clarify")
        totals[label] = (correct, reads, model_calls)
        print(label, "correct, reads, model calls:", totals[label])

    assert totals == {"fixed": (3, 5, 0), "model-directed": (4, 5, 4)}


if __name__ == "__main__":
    main()
```

| Path | Correct fixture outcomes | Tool reads | Model selections |
| --- | ---: | ---: | ---: |
| Fixed canonical route | 3 of 4 | 5 | 0 |
| Model-directed route | 4 of 4 | 5 | 4 |

These are observed fixture counts. No model served the inputs, the fixture stops before a write, and service latency was not measured. The tests expose one possible source of benefit. The fixed baseline lacks the approved partner route. A second fixed baseline could branch on a recognized partner reference and test whether that rule recovers the same case.

For a deployment decision, freeze a representative, held-out set of ordinary, ambiguous, and partner cases. Add delays, revoked access, and lost receipts under the same downstream contract. Compare quality by case type, unsafe or duplicate effects, latency, cost, and review workload. Compare both approaches over repeated runs if the model can produce different routes. A model can earn its place when route choice requires interpreting varied requests that a clear rule handles poorly.

## 8.11.15.3 Try a better fixed baseline

The web form adds a reliable partner-reference field. How does that change the experiment?

**Worked answer.** Give the fixed workflow a rule that routes recognized partner references to the approved partner roster. Run both paths on the same held-out questions, including references missing from the form and cases with conflicting matches. If the rule captures most gains at lower cost, Guide can keep the fixed path for those cases and evaluate model routing where the choice remains open.

Durability makes Guide’s decisions recoverable and its effects accountable after the first worker disappears. Whether a model or a rule chose the route, the system still owes the caller a verifiable account of what happened to `visit-17`.

## Sources

- Anthropic describes fixed orchestration, model-directed execution, and the trade-offs of adding agency. [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Anthropic discusses evaluating final outcomes, trajectories, repeated runs, and representative cases. [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

Verified on: 2026-12-29
