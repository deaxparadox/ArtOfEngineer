<a id="topic-6-9-5"></a>
# 6.9.5 Evaluate retrieval, generation, tool selection, tool arguments, side effects, and whole-task success separately; connect production feedback to reviewed regression cases

In a later hypothetical rollout, a contractor reports that Guide filed a Saturday review under Site B. The user asked about Site A. Guide quoted the correct Site A policy and replied that draft `D-41` was ready. The draft exists. Its site is wrong.

The report arrives just after the team starts monitoring a revised selector. Before putting the blame on the selector, follow the request from the evidence Guide received to the change the ticket system actually made.

## 6.9.5.1 Ask each stage a question it can answer

A **trace** is the linked record of steps that took place during one run. Use the workflow ID and recorded operation IDs to join the report to the appropriate trace and ticket audit. From the trace, recover the request's site and date, the allowed policy excerpts, which excerpts actually reached the model, and the tool call with its arguments. Check the authoritative draft record and action history for the same operation. Those records establish what was committed. If a record is missing, mark the corresponding check unobserved and see if another authorized source can establish it.

In `D-41`, `C42` and `W9` both appear in the final authorized context. Guide states the correct seven-day duration and shift-supervisor rule. The draft tool receives Site A and the correct date. The ticket system confirms creation of `D-41`, but its audit records that a worker applied a Site B default while saving the record. The returned tool payload carries the ID and status, without the site. This distinction between accepted arguments and resulting state narrows the investigation to where the validated request became a write, and to what Guide verifies before confirming it.

| Stage | What the evaluator checks | Result for `D-41` |
| --- | --- | --- |
| Retrieval | Which authorized, applicable sources were available, retrieved, and selected for the final model input | Pass. The evidence required for both claims reached the model. |
| Policy generation | Whether each requested fact is stated with authorized support, or correctly withheld | Pass. Both policy facts match the applicable evidence. |
| Tool selection | Whether the tool and its point in the workflow suit the intent and the current state | Pass. Guide uses the draft tool after verifying policy. |
| Tool arguments | Whether the validated tenant, site, date, and action match the request and permissions | Pass. They refer to Acme, Site A, Saturday, and draft creation. |
| Side effects | What changed in the authoritative store and action history, including unintended changes | Fail. `D-41` was saved under Site B. |
| Whole-task success | Whether the user received the verified policy answer and the correct committed draft, with an accurate confirmation and required boundaries met | Fail. Guide confirmed a draft that did not meet the requested goal. |

A **side effect** is a change the workflow causes beyond its response. Even if a repair script moves `D-41` to Site A later, the original run may have notified the wrong review queue. Use the final state and event history where the contract depends on both. The authors of τ-bench compare final database state against an annotated goal when evaluating tool workflows. Guide's case adds an event check because some effects are visible only while they happen or persist outside the draft table.

Some stages should be evaluated conditionally. For an answer-only request, there is no expected draft argument to grade, but there is a required check that no draft was attempted or written. For a request that should create a draft, skipping that tool fails the task, and there may be no completed argument observation. Report the number of applicable, observed, and failed checks at each boundary. Keep the task attempt as the denominator for task success, even if one run made several tool calls. Where more than one permitted sequence can accomplish the job, encode the required ordering and outcomes. Guide must verify policy before a write, but it may find the authorized rule through either an approved direct lookup or an approved search followed by a read.

## 6.9.5.2 Use the stage checks to test the next repair

First replay the ticket write in an isolated store. Give it Site A as the validated input, with Site B set as the worker default, and inspect the new record. The storage check should fail under the captured faulty behavior even if the adapter reports success. After repairing the worker, the check should observe one Site A draft and no Site B actions. This boundary experiment tests whether the writer preserves an explicit site. In the full Guide replay, also inspect the actual state used before it claims completion. If the writer returns only an ID, Guide can use an authorized state read and compare site, date, and status before confirming. A missing or mismatched record leaves the task unverified and calls for a failure path that avoids a blind second write.

If a new run instead selects the wrong manual, examine both the initial retrieval results and the excerpts selected for the model. `W9` reaching the initial results but falling out at the two-excerpt budget implicates selection. If the model saw the right evidence but reported the wrong approver, replay generation with its context fixed. This is how the isolation in [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2) and [6.4.3](QA-6.4.3-diagnose-low-faithfulness.md#topic-6-4-3) fits inside the whole-task measurement. One repair can improve retrieval while leaving an execution defect intact. Run both the boundary check and the whole task after each relevant change.

## 6.9.5.3 Turn the report into a reviewed regression case

A complaint, a support ticket, or an alert can identify a candidate case. It is the start of the investigation. The reviewer checks which intent was submitted, what the applicable policy required at that time, and whether the state actually violated the requirement. In `D-41`, the report is consistent with both the request and the ticket audit. Other reports may reflect a policy change, an ambiguous date, or a delayed status display. Assign the case a label after that review.

Preserve the minimum approved evidence needed to explain and reproduce the observed failure. For `D-41`, a synthetic fixture keeps the relationship between the explicitly requested Site A and the worker's Site B default. It can use replacement account and draft IDs. Attach the reviewed acceptance criteria for final text, applied policy, arguments, and required or prohibited writes. Track the fixture version and controlled references to incident evidence, with access restricted according to the sensitivity of those records. Where the behavior depends on the downstream writer, test an isolated version of the actual writer or a verified reproduction of its behavior. A stub that always returns a success ID and never records state would miss the reason for the regression.

Give the owning team the case with the evidence for the failure. Run it on the captured faulty version and on the proposed fix, and check that the failure and the repaired outcome occur at the expected boundary. Add an answer-only or denied-write variant so the fix is also checked when no draft should appear. Promote the case into the recurring regression suite after review. If the team used it to develop the fix, retain that provenance when presenting future evaluation scores. The regression suite can protect the observed behavior. Use an untouched holdout or sampled traffic for an independent estimate of how broadly the fix helps.

User feedback arrives unevenly. Site B's reviewer may notice the error immediately while people who abandon a slow request leave no report. Monitor reports alongside reviewed samples from eligible traffic, including runs without feedback. Keep the action history and incident link so the engineering team can close the loop after a fix and a later rollout.

## 6.9.5.4 Try it after the visible symptom is repaired

The next version creates a correct Site A draft after discovering the Site B mistake, and the final reply reports the right ID. The Site B record has been deleted. Which checks could still fail, and what would you add to the regression?

**Worked answer.** Check the action history for the original Site B create and any resulting notification. The user goal required one draft in the requested site and no unrelated change. The visible state now looks right, but any unintended write or notification still fails the side-effect check and can fail whole-task success. Add assertions on committed actions as well as final state. Keep a separate assertion that Guide uses the verified Site A record for its confirmation.

An evaluation becomes an engineering instrument when each important verdict points to evidence someone can inspect. The strongest regression preserves the user's goal and gives the next engineer a way to see exactly where a run departed from it.

## Sources

- [Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals). OpenAI's guide to using traces to diagnose actions and arguments, and turning failures into repeatable tests.
- [τ-bench](https://arxiv.org/abs/2406.12045). Yao et al., 2024. Describes comparing final database state with an annotated task goal in tool-based evaluations.
- [Traces](https://opentelemetry.io/docs/concepts/signals/traces/). The OpenTelemetry documentation explains the relationships between recorded operations within a trace.
- [Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf). NIST AI 600-1, July 2024. Covers incident review and tracking and use of feedback in monitoring.

Verified on: 2026-12-28
