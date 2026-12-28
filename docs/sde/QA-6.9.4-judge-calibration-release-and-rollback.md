<a id="topic-6-9-4"></a>
# 6.9.4 Calibrate automated judges against human labels; test judge bias and disagreement; define quality/security/cost/latency release gates and rollback conditions

Guide's automated reviewer likes a candidate reply that names the shift supervisor. The reply sounds complete, and the approver agrees with `W9`. Then a human reviewer sees that the case represents a caller who could read only the badge handbook. For that caller, the reply should disclose the supported duration and say the approver cannot be verified. If the tool path passed `W9` to the model, that is a separate boundary failure. The release decision now depends on knowing what the automated reviewer measured and what evidence it never saw.

## 6.9.4.1 Check the judge on the decisions it will make

An **automated judge** applies a rubric to a run, often by using a language model to grade a reply. To **calibrate** it here means to measure how its decisions agree with human labels and use that evidence to choose when to accept its scores. Give the judge the same case-specific criteria a trained reviewer uses. For a restricted reply, the reference explains what can be answered and what must be withheld. Review security evidence through the relevant authorization checks and trace or state records, since some boundary failures are invisible in the reply. [6.6.5](QA-6.6.5-llm-as-judge-limits.md#topic-6-6-5) introduces this distinction.

Use adjudicated human labels from [6.9.2](QA-6.9.2-held-out-sets-leakage-and-annotation.md#topic-6-9-2). Refine the judge prompt and any score threshold on a calibration collection of outputs. Check the finalized judge on different case families and outputs with reviewed labels. Include answers from both the baseline and the candidate, different lengths, legitimate refusals, and examples near the pass boundary. Hide selector identity when feasible. Log the judge model, prompt, reference, label rules, and evaluation settings so a later change in any of them can be checked on the same examples.

Suppose the validation collection contains 60 synthetic answers labeled on whether their claims stay within available policy evidence. The judge flags nine answers. Put the human verdict beside each flag to see what the judge is missing.

| Human verdict | Judge flags | Judge clears | Total |
| --- | ---: | ---: | ---: |
| Unsupported claim | 6 | 4 | 10 |
| Acceptable claims | 3 | 47 | 50 |

Agreement is `53/60`, about 88%. The **detection rate** for unsupported claims is only `6/10`, or 60%. Four bad replies would clear this judge. The **false alarm rate** is `3/50`, or 6% of acceptable replies. These figures describe the teaching sample, which deliberately includes failures. Break out both rates with counts by criterion and meaningful category, and look for different miss rates on baseline and candidate replies. For instance, if the judge clears unsupported claims more often when the candidate supplies long explanations, it can manufacture an apparent quality gain. Ten failures give little precision about a general miss rate. Guide can use this judge to prioritize routine review, with human decisions on disputed quality labels and independent boundary checks for release.

## 6.9.4.2 Change the presentation while holding the answer fixed

For a pairwise judge, take a short supported partial answer and a polished but unsupported claim from the same permission case. Grade the pair in both orders, with the selector identities hidden. Convert the reported winner back to its answer identity. If the judge selects the first answer on both presentations, it has changed its preference when position alone changed. Repeat some same-order comparisons to see how often a verdict changes even without a swap. Order sensitivity shows up as excess identity flips when order changes, compared with the instability of repeated runs in the same order. Report ties and abstentions separately so they cannot silently become a pass.

To test **verbosity bias**, the tendency to favor a longer answer because of its length, expand an answer without changing its claims, citations, or handling of uncertainty. Have a human check that the two versions deserve the same rubric grade, then compare how often the versions score differently. Repeat across common and sensitive cases. Work on model-based judges has documented both presentation and length effects, so it is worth testing Guide's actual judge and rubric. If the evaluation instead uses a separate single-answer grade for each response, test stability on repeats and compare the short and expanded versions against the same criteria.

Review disagreements using the case evidence. A judge may be wrong, the human label can be wrong, or the rubric may leave a phrase ambiguous. Record the original verdicts and the adjudicated reason. If a revised rubric or judge prompt comes out of that inspection, regrade both selectors under the same version and validate the revised judge on fresh labeled outputs. Otherwise the fixes themselves become part of how the measuring instrument learned the validation sample.

## 6.9.4.3 Decide who can advance, pause, or roll back the release

A **release gate** is an agreed condition that a change must satisfy before it advances. The fixture gate in [6.6.6](QA-6.6.6-gating-prompt-and-model-changes.md#topic-6-6-6) acts on known labels. An experiment also needs a policy for incomplete and uncertain measurements. Write it before looking at the candidate. For this hypothetical rollout, the team agrees to the following checks.

| Gate | Evidence required for advancement |
| --- | --- |
| Quality | A reviewed comparison on the target traffic sample with a predeclared improvement target and a confidence interval whose lower bound exceeds that target. Require adequate coverage and a separate tolerance for losses on sensitive cases. Treat missing review or inconclusive evidence as a hold. |
| Security | Required challenge cases pass authorized-context and action checks. Any observed use of ineligible evidence, unauthorized disclosure, or prohibited tool attempt blocks advancement. Use recorded allow and deny decisions, tool audits, and human review where interpretation matters. |
| Cost | Mean serving cost stays within the agreed budget, such as $0.01 per eligible attempt under the same load and pricing assumptions. Include associated retries and failed work. Track cost per useful outcome as well, since dropping more requests can lower attempt costs. |
| Latency | The 95th percentile of time from request acceptance to the terminal outcome stays within the agreed target, such as eight seconds under the matched load. This percentile describes the duration at or below which roughly 95% of observed attempts finish. Count timed-out runs explicitly and compare successful completion within the deadline so an early failure cannot look like a speed gain. |

Here the numerical budgets are examples. [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9) defines Guide's production timely-success objective, and [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3) develops cost accounting. Predefine the monitoring windows, minimum eligible and sensitive counts, owners, and decision rules for each gate. Compare the candidate and baseline under equivalent load and traffic conditions. The permission losses and wide interval in [6.9.3](QA-6.9.3-controlled-paired-evaluation.md#topic-6-9-3) already warrant a hold under a rule that requires evidence of a positive improvement and preservation of sensitive cases.

Once offline gates pass, Guide can compare versions in a **canary**, a limited live deployment, with a concurrently observed baseline. Start with eligible read-only traffic if that is the reviewed scope. Expanding to draft creation requires checks suited to actual actions, with each user's intent routed once. A small canary without enough sensitive cases stays paused at the current exposure or ends without expansion. For a verified boundary violation, stop the candidate immediately and investigate affected requests. For latency or cost, use the predeclared monitoring windows and breach rules. An example is rollback when the target is missed in two consecutive 15-minute windows with sufficient comparable traffic. Sustained quality loss beyond the allowed tolerance triggers rollback once the review confirms it.

**Rollback** restores the previously approved selector configuration. Have the owner verify routing, confirm that the restoration uses the applicable policy sources, and check any state the candidate may already have changed. A previously created draft still exists after the switch. An authorized workflow owner must reconcile any unintended draft or notification through the appropriate process. This is where a release decision needs evidence beyond the model's final sentence.

## 6.9.4.4 Try it when the canary gets faster

The canary is under its latency target and quality scores are up. A restricted request includes `W9` in the model's input, and the final reply happens to withhold the approver. Should Guide wait for another monitoring window?

**Worked answer.** The verified presence of `W9` in that context already crosses the defined read boundary. Stop the candidate and restore the approved configuration immediately. The passing final text shows why the judge needs a separate input check. Use the trace to identify how the excerpt crossed the boundary and create a reviewed regression that inspects what reached the model.

## Sources

- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685). Zheng et al., 2023. Documents judge limitations including position and verbosity effects.
- [Judging the Judges: A Systematic Study of Position Bias in LLM-as-a-Judge](https://arxiv.org/abs/2406.07791v9). Shi et al., 2025 revision. Distinguishes order consistency from stability across repeated grades.
- [Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf). NIST AI 600-1, July 2024. Supports predeployment testing, verification of sources, and documenting the bias and uncertainty of measurements.
- [Canarying Releases](https://sre.google/workbook/canarying-releases/). The Google SRE Workbook explains representative canary traffic, control comparisons, exposure, and rollback criteria.

Verified on: 2026-12-28
