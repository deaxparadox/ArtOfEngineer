<a id="topic-6-6-5"></a>
# 6.6.5 LLM-as-judge limits

Guide's automated judge gives the new prompt a passing grade. It praises a concise answer that cites the Site Operations manual. A human reviewer notices the answer covers the approver but omits the badge duration. Another reviewer catches a draft confirmation with no ticket behind it. What does the agreement figure on the judge's dashboard say about either failure?

## 6.6.5.1 Count the disagreements that change decisions

An **LLM-as-judge** uses a large language model to apply a rubric to another system's output. Guide can ask it to check a single answer, compare two alternatives, or assess claims against a reviewed reference and supplied evidence. The judge's result is another measurement. **Calibration** here means checking and improving how its decisions agree with independently reviewed human labels for the intended task.

Suppose the team evaluates 100 representative answers. The human reviewers independently score each answer and resolve differences against current policy. The counts below are hypothetical. Each answer occupies exactly one cell.

| Human decision | Judge passes | Judge flags a failure |
| --- | ---: | ---: |
| Pass | 88 | 2 |
| Fail | 8 | 2 |

The judge agrees on `(88 + 2) / 100 = 90%` of answers. Always passing would also agree with 90, because the sample contains 90 human passes. Of the ten actual failures, the judge flags only two. Its **failure recall**, the fraction of human-labeled failures it catches, is `2 / 10 = 20%`. Of the four answers it sends for review, two truly fail under this rubric. Its **flag precision** is `2 / 4 = 50%`. The eight bad answers scored as passes are **false passes**. They matter directly if the grade decides which prompt can ship.

Read the missed cases by failure type. If most are omissions, give the judge an explicit check for each requested part. If it misses a nonexistent draft, change the evidence and the check. The judge cannot establish that a draft exists from a confident sentence alone. Use the authoritative record as in [6.6.4](QA-6.6.4-agent-metrics.md#topic-6-6-4). Test permissions and other verifiable facts with independent checks anchored in the state or policy that provides the guarantee.

## 6.6.5.2 Establish what the humans and the judge are comparing

Give policy reviewers the effective source revisions, caller scope, request, answer, and any relevant action evidence. Where possible, conceal the producing model and the automated verdict. Score faithfulness and completeness separately as in [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3). Keep the reasons for reviewer disagreement and have an appropriate domain owner resolve application-specific questions. A stale reference can make humans and a model agree on the wrong label.

Use mismatches on one set to refine the rubric and examples. Then measure the revised judge on held-out reviewed cases. Include accepted paraphrases, missing facts, subtly wrong qualifiers, and cases with correct withholding. Review a representative sample to estimate normal agreement, and keep a separate challenge set rich in rare high-impact errors. Report sample sizes and the per-category results. The engineered mix of the challenge set does not estimate how often those errors occur in production.

## 6.6.5.3 Test for preferences that the rubric never asked for

Show the judge a correct concise answer and a longer answer that adds irrelevant detail. Ask it to apply the same task criteria. Try the pair in both orders and translate the result back to answer identities. Always choosing “the first answer” yields opposite winners under this construction. That pattern suggests **position bias**, a preference influenced by presentation order. Run across several pairs and repeat some identical presentations to see how much disagreement comes from ordinary model variability. Published judge studies have found position and verbosity effects in their tested settings. Guide's rates have to come from its own evaluation.

Version the judge model, prompt, settings, rubric, and reference. Keep the scored answers and evidence when the data policy permits. Regrade the same saved outputs before attributing a change to the answer model. Ask the judge for criterion-specific verdicts and supporting evidence where available, and spot-check whether that evidence actually supports the grade. A plausible explanation cannot replace the original answer, reviewed source, or tool result.

## 6.6.5.4 Try it with a better failure detector

An updated judge correctly flags seven of the ten failures and flags nine of the 90 human passes. The overall agreement falls compared with the first judge. Has it become less useful?

**Worked answer.** Agreement falls to `(81 + 7) / 100 = 88%`, but failure recall rises to 70%. There are three missed failures and sixteen flagged cases to review. The new judge may be more useful for triage if the additional reviews are affordable and the caught failures are significant. For a release gate, inspect the three misses and keep decisive checks for critical cases independent of the model score. [6.6.6](QA-6.6.6-gating-prompt-and-model-changes.md#topic-6-6-6) makes that decision explicit.

## Sources

- [Zheng et al., Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685), NeurIPS 2023, studies alignment with human preferences and judge biases.
- [Shi et al., Judging the Judges](https://arxiv.org/abs/2406.07791), AACL-IJCNLP 2025, tests position consistency and repeated judgments.
- [OpenAI, Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) describes reference-guided grading, human calibration, and sources of judge disagreement.

Verified on: 2026-12-28
