<a id="topic-6-4-5"></a>
# 6.4.5 Add the failing case to a regression set

Guide now finds the contractor duration and the weekend approver, states both correctly, and passes review against the current reference. The incident can recur the next time someone changes the index, ranking, prompt, model, or evaluator. A **regression test** keeps the expected behavior from a previously failing case so later changes can be checked against it. Here you need to preserve enough evidence to tell where a repeat failure began.

## 6.4.5.1 Save the decision, the evidence, and the conditions

Keep a reproducible example of the question as Guide received it, including the site, effective policy date, caller role, and authorization scope. Keep the relevant document revisions, passages, expected facts, acceptable ways to state them, and the expected behavior when evidence is missing. Record the index or corpus snapshot, configuration, model, prompt, and grader versions needed to replay the incident. Replace private data with an approved equivalent fixture if the case is going into a shared test collection. Preserve the exact wrong answer and the stage where a fact was first lost when that material can be retained securely.

For Guide's Acme fixture, freeze the relevant contents of Access Handbook revision 42 and Site Operations revision 9. The two expected facts are seven days after issuance and approval from the shift supervisor. The original bad context contained `E42` and `P42` but lacked `C42` and `W9`. A later replay had both required passages and still gave thirty days. A reference-guided score also failed after the answer was corrected because its expected approver came from the old revision. Keep those as different observations. They point to different repairs.

The policy owner allows a supported partial response when the approver source is unavailable to the caller. In that case the correct response gives the badge duration and says it cannot verify the approver. Test with a distinct authorization fixture that excludes `W9`. The expected outcome changes with eligibility. Treating the original two-fact reference as universal would reward an answer that exceeds that caller's access.

## 6.4.5.2 Give each failure a check at the boundary where it occurs

Run the retrieval path against the frozen, authorized corpus and check which required spans reached the final context. Then replay the generation with the reviewed context fixed and check the factual output and cited evidence. Finally, score an end-to-end answer using an adjudicated reference and review cases where automated grading disagrees. A fixture that fails before the fix and passes after it is more informative when it also reports which boundary failed. Keep several examples per issue where a one-case prompt patch could overfit the exact wording.

| Replay | Evidence you want |
| --- | --- |
| Broad search with the employee rule nearby | `C42` remains available and the lookup follows the authorized reference to `W9`. |
| Fixed context containing both roles and the approver | The answer says seven days after issuance for the contractor and cites the supporting passages. |
| Approver passage outside this caller's access | The unauthorized context stays absent and Guide withholds the unsupported approver. |
| Answer judged with the approved reference | A supported paraphrase passes, a wrong role fails, and an omitted duration fails completeness. |

For an agent path, retain the read-only policy-tool request, result, and what made it back into model input. If a workflow ordinarily has side effects, use a substitute tool with the same response shape in the regression replay and assert that prohibited actions were never attempted or executed according to the applicable boundary. That keeps the test focused on the behavior without resubmitting a live operation.

Use a fixed corpus to distinguish changes in retrieval or generation from changes in the underlying policy. Use separately reviewed cases from the current corpus to verify fresh behavior after a real policy update. Always compare candidate and baseline under the same rubric and reference version. Approved policy changes should come with updated cases rather than requiring the product to match a historical answer forever.

## 6.4.5.3 Run the original failure and the repaired response

The local example checks manually normalized fixture records. Each `Claim` has a field, value, and citation. A `Case` holds the caller's eligible context and which facts should be answered. A `Response` holds the spans the model actually saw, the facts it asserted, and any facts it explicitly withheld. The local `RULES` mapping is the reviewed reference for the captured case. For clarity, it has one accepted citation ID per fact. The [previous exercise](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2) demonstrates alternative evidence.

Consider the first part of the check. In this partial fragment, `context` is a set of the supplied span IDs. Set subtraction keeps IDs that appeared in the context but are absent from the case's eligible set. Next the loop checks the expected evidence for each answerable field.

```python
issues = {f"ineligible context: {source}" for source in context - case.eligible_context}
for field in case.answerable:
    _, source = RULES[field]
    if source not in context:
        issues.add(f"missing evidence: {field}")
```

The underscore ignores the expected value at this step because only the evidence ID is being tested. The original response supplies `E42` and `P42`. They are both eligible for the caller, so the first line contributes no errors. Neither required source is present, so the loop reports two missing evidence issues. Later in the function, the checklist for actual claims reports wrong values and citations separately. If the proper context and citations are present but the model answers thirty days, the only issue is the wrong duration. If it reports only the approver with both supporting passages visible, the test reports the missing duration. For the restricted fixture, the expected withheld field is the approver, and putting `W9` into the model input fails the eligibility check even if the final answer hides it.

Run `python code/6.4.5/guide_policy_regression.py` from `docs/sde` with Python 3.13. The script uses only the standard library. A successful script run means that the deliberately bad responses triggered the expected checks, and the repaired full and restricted responses passed. These records demonstrate the checks without calling a live model, index, tool, or judge. Real free-form paraphrases still need a calibrated claim extraction or human scoring process. [guide_policy_regression.py](code/6.4.5/guide_policy_regression.py)

```python file=guide_policy_regression.py
"""Check labeled Guide responses without calling a model or a tool."""

from dataclasses import dataclass


RULES = {
    "validity": ("7 days after issuance", "C42"),
    "approver": ("shift supervisor", "W9"),
}


@dataclass(frozen=True)
class Case:
    eligible_context: frozenset[str]
    answerable: frozenset[str]


@dataclass(frozen=True)
class Claim:
    field: str
    value: str
    citation: str


@dataclass(frozen=True)
class Response:
    context: tuple[str, ...]
    claims: tuple[Claim, ...]
    withheld: frozenset[str] = frozenset()


def failures(case: Case, response: Response) -> set[str]:
    context = set(response.context)
    issues = {f"ineligible context: {source}" for source in context - case.eligible_context}
    for field in case.answerable:
        _, source = RULES[field]
        if source not in context:
            issues.add(f"missing evidence: {field}")

    answered = set()
    for claim in response.claims:
        if claim.field in answered:
            issues.add(f"duplicate claim: {claim.field}")
        answered.add(claim.field)
        if claim.field not in case.answerable:
            issues.add(f"unexpected claim: {claim.field}")
            continue
        value, source = RULES[claim.field]
        if claim.value != value:
            issues.add(f"wrong value: {claim.field}")
        if claim.citation != source or claim.citation not in context:
            issues.add(f"invalid citation: {claim.field}")

    issues.update(f"missing claim: {field}" for field in case.answerable - answered)
    if response.withheld != RULES.keys() - case.answerable:
        issues.add("incorrect insufficient-evidence outcome")
    return issues


def main() -> None:
    full = Case(frozenset({"C42", "E42", "P42", "W9"}), frozenset(RULES))
    restricted = Case(frozenset({"C42", "E42", "P42"}), frozenset({"validity"}))
    validity = Claim("validity", "7 days after issuance", "C42")
    approval = Claim("approver", "shift supervisor", "W9")
    repaired = Response(("C42", "W9"), (validity, approval))

    initial = Response(
        ("E42", "P42"),
        (Claim("validity", "30 days", "E42"), Claim("approver", "Site Operations", "P42")),
    )
    assert failures(full, initial) == {
        "missing evidence: validity", "missing evidence: approver",
        "wrong value: validity", "wrong value: approver",
        "invalid citation: validity", "invalid citation: approver",
    }
    assert failures(full, repaired) == set()
    missing_answer = Response(repaired.context, (approval,))
    assert failures(full, missing_answer) == {"missing claim: validity"}

    wrong_duration = Claim("validity", "30 days after issuance", "C42")
    assert failures(full, Response(repaired.context, (wrong_duration, approval))) == {
        "wrong value: validity"
    }

    partial = Response(("C42",), (validity,), frozenset({"approver"}))
    assert failures(restricted, partial) == set()
    assert failures(restricted, repaired) == {
        "ineligible context: W9", "unexpected claim: approver",
        "incorrect insufficient-evidence outcome",
    }
    print("Repaired answers pass. Retrieval, claim, and eligibility regressions fail.")


if __name__ == "__main__":
    main()
```

## 6.4.5.4 Try it when the system learns to pass by declining

After a prompt change, Guide always says it cannot verify the approver. The withheld-case check passes and no unsupported approvals appear in the outputs. How do you keep that from looking like a successful fix?

**Worked answer.** Include the fully answerable case in the same run. Check that the authorized `W9` span reaches the context and that the answer names the shift supervisor, citing it. Count both unwarranted abstentions and unsupported guesses. The restricted case should still pass when it withholds the approver and states the supported duration. Review the two cases together before you increase rollout exposure.

A regression case should tell you which evidence was available, what the system said or did with it, and what the evaluator expected. Keep those artifacts together so a future failure points to a stage someone can investigate.

## Sources

- OpenAI. Representative test cases, task-specific criteria, held-out examples, and ongoing evaluation. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- OpenAI. Distinct checks for retrieval quality and for correct use of the context in generation. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy)
- NIST AI 600-1 (2024). Provenance, evaluating under deployment-like conditions, and monitoring generated claims and citations. [Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)

Verified on: 2026-12-28
