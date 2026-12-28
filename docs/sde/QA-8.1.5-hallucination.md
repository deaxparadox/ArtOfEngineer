<a id="topic-8-1-5"></a>
# 8.1.5 Hallucination

Guide replies, “Your contractor badge lasts thirty days and the shift supervisor approves Saturday access.” The reply cites `C42` and `W9`, the excerpts the team expected. The second fact is correct. Open `C42` and the first falls apart. It says seven days after issuance. Thirty days comes from a different rule for temporary employees. The citation makes the first claim easy to investigate, and the check exposes a failure that fluency alone hid.

## 8.1.5.1 Separate what is true from what the evidence supports

**Hallucination**, called **confabulation** in NIST's generative AI profile, refers to plausible generated content that is false or diverges from its inputs. For a policy assistant, distinguish factual correctness against the applicable authority from **faithfulness**, whether the claim follows the evidence supplied in this run. Imagine that a caller can read `C42` but Guide never received authorized evidence for the approver. “The shift supervisor approves” can agree with the policy owner's record and still be unsupported for this request. Guide's contract allows a partial reply with the badge duration and an explicit statement that it cannot verify the approver. [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3) shows why faithfulness, completeness, and relevance are scored separately.

The decoder in [8.1.3](QA-8.1.3-temperature-and-top-p.md#topic-8-1-3) chooses a plausible continuation. It may produce a familiar rule even when the question needs an exact site, date, and role. It can also copy a nearby number from a source with the wrong scope. Retrieval gives the model evidence to work from. The application still needs to check that the source applies, that the claim follows it, and that any claimed external action occurred. For a high-consequence fact, make those checks part of the workflow.

First identify the material claims. Here the duration, the clock's starting event, and the approver are separately testable. Check whether the cited passage applies on the requested date and site, whether this caller may receive it, and whether the wording of the claim follows it. A link can resolve to an existing document and still fail that last check. The ALCE citation benchmark studies fluency, correctness, and citation quality as separate dimensions for a similar reason.

## 8.1.5.2 Replay with one thing changed at a time

Use the same question and caller in the first three rows. In the last row, change only the caller's eligible policy evidence. The important comparison is between the claimed fact and the evidence that actually reached the generation call, under the policy applicable to that case.

| Final evidence and answer | Diagnosis | Next check |
| --- | --- | --- |
| `E42` and `W9` reach the model. It answers thirty days for the contractor. | The applicable duration evidence is missing. The employee excerpt cannot support this claim. | Find out whether `C42` was absent from search or discarded during selection. |
| `E42`, `C42`, and `W9` reach the model. It still answers thirty days and cites `C42`. | The necessary evidence was present. The claim diverges from its cited passage. | Replay with the same evidence, then change the wording or remove the inapplicable distractor in a controlled comparison. |
| `C42` and `W9` reach the model. It only mentions the shift supervisor. | The claim it makes is supported. The requested duration is missing. | Score completeness independently so a check for unsupported claims can pass without hiding the omission. |
| A restricted caller's context has `C42` only. Guide gives seven days and says it cannot verify the approver. | Correct partial handling for this caller. | Check that `W9` never entered model input or a shared answer cache for the caller. |

If the supposed right answer comes from a different manual revision, fix the reference before tuning the model. [6.4.4](QA-6.4.4-audit-the-reference-answer-and-judge.md#topic-6-4-4) shows how a stale answer key can make a corrected output look wrong. Judge a reference, model, and corpus together at their recorded versions. When comparing changes, include answerable, contradictory, stale, and restricted cases so improvements in refusal behavior cannot hide more missing answers on ordinary questions.

## 8.1.5.3 Put verification where the failure can be observed

Assemble applicable evidence before prompting, including the role, site, date, and authorized source revisions. Ask for the supported result with evidence, and define a supported partial or unavailable response when part of the task cannot be verified. For fields that have a canonical source, compare the actual value at the application boundary. For free-text explanations, inspect important claims against the cited excerpts and send ambiguous high-impact cases to review. Asking the same model whether it is sure can provide a diagnostic clue. The authoritative policy and independently checked actions supply the evidence needed for a verdict.

Reuse the runnable regression from [6.4.5](QA-6.4.5-add-a-regression-case.md#topic-6-4-5). Run `python code/6.4.5/guide_policy_regression.py` from `docs/sde` with Python 3.13. Its fixtures contain manually normalized claims and evidence. The checks exercise missing evidence, a wrong supported-looking duration, omissions, and the approved partial response. The executed fixture checks these distinctions without requiring a generated answer or free-text fact extractor. Extend it with a reviewed example before treating an observed failure as a regression the team can measure.

## 8.1.5.4 Try it when a model reports success after a timeout

Guide says “Draft D-41 is ready,” but the write tool timed out and returned no draft ID. A text grader says the response looks complete. Which observation settles the task?

**Worked answer.** Look up the write by its original operation ID in the authoritative ticket system. The timeout leaves the outcome uncertain. If a verified draft exists and matches the requested site and date, Guide can report its real ID. If the state is uncertain, report the write as unverified and use the workflow's reconciliation rules before retrying. The model's sentence is a claim about state. The next lesson gives Guide a predictable place to put claims so the application can check them.

## Sources

- [Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile, section 2.2](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf#page=10). NIST AI 600-1, July 2024. Defines confabulation and discusses the risk of plausible false outputs.
- [Enabling Large Language Models to Generate Text with Citations](https://aclanthology.org/2023.emnlp-main.398/). Gao et al., 2023. Introduces ALCE and evaluates correctness and citation quality alongside fluency.

Verified on: 2026-12-28
