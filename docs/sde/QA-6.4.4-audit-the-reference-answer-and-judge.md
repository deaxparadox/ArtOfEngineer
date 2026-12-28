<a id="topic-6-4-4"></a>
# 6.4.4 Audit the reference answer and judge

Guide finally answers, “Your contractor badge expires seven days after issuance. The shift supervisor must approve Saturday entry.” It cites `C42` and `W9`. The evaluation dashboard still marks the response wrong. Before changing the prompt again, find out what the evaluation expected and why it rejected a policy owner's answer.

## 6.4.4.1 Confirm what the two passing scores established

[Context recall](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2) asks whether the required facts reached the model. [Faithfulness](QA-6.4.3-diagnose-low-faithfulness.md#topic-6-4-3) asks whether the answer's claims follow from the supplied context. They can both score 100% while an answer leaves out something important. If the model receives both rules and names only the approver, its only claim has support. The expiration question remains unanswered. The same two scores could also be high if the whole evaluation is based on the wrong effective policy. Before auditing the grade, confirm the response actually answers both parts, for the right role, site, date, and policy revision.

In this fixture the answer is complete, and Acme's policy owner confirms the two applicable sources. Compare the answer with the **reference answer**, a saved expected answer with its applicable policy and context. The reference for this case was written before Site Operations revision 9. It still says the facilities coordinator approves Saturday entry. At the answer's effective date, revision 9 names the shift supervisor. A judge comparing with the stale reference can apply its instructions consistently and still report the wrong result.

## 6.4.4.2 Change the reference and the grader independently

Freeze the response, question, evidence, and request scope. Retrieve the exact reference and rubric the evaluation used. A **rubric** is the set of criteria that define what counts as a pass. Check the reference against the authoritative policy as of the request date. If it is stale, create an updated version with the owner, effective interval, and cited source. Keep the historical case if older questions remain in scope. A June question for which revision 8 was effective can still need its own valid answer.

Next check the **judge**, the code or model that applies the rubric. Replay the same response under the old and corrected references, holding the judge fixed. Suppose the grader still rejects a corrected answer that says “approval from the supervisor assigned to the shift.” The policy owner confirms that this is an acceptable paraphrase. Compare that response with “a shift supervisor must approve” under the same reviewed rubric. If only the exact wording passes, determine whether the task actually requires a standardized label. For a prose answer, score whether the role is correct and supported. For a machine-readable role field, a canonical value may be a genuine contract.

| Fixed answer and evidence | Changed input | Interpretation in this fixture |
| --- | --- | --- |
| Correct seven-day rule and shift-supervisor approval | Current reference in place of the older one | A changed grade identifies the reference as a contributor. |
| Correct answer with a supported paraphrase | Claim-based rubric in place of exact prose match | A changed grade points to the scoring rule if a reviewer confirms equivalence. |
| Same answer pair and rubric in a preference test | Swap the presentation order | A changed preference suggests order sensitivity. Check several pairs before deciding how to use the grader. |

A **model judge** uses another language-model call to apply criteria or compare responses. Zheng and colleagues documented biases such as order and verbosity preference in their tested model judging settings. That finding gives you a check to run here. It does not tell you whether Guide's particular grader is biased. Keep the grader's model, prompt, settings, input snippets, result, and reported evidence together so another person can reproduce the decision.

## 6.4.4.3 Use human review to correct the evaluation

Give an authorized policy reviewer the request scope, the effective passages, and the answer. Where practical, hide which model produced it and what score it originally received. Ask for a decision on each required fact and an evidence citation. If two reviewers disagree about whether a supervisor title is equivalent, ask the policy owner to resolve the terminology and document that choice in the rubric. If Acme has several sites with different rules, split the test by site instead of forcing a single answer.

Use that reviewed result to check the automated judge on accepted paraphrases, wrong values, missing parts, and unsupported citations. Keep a reviewed sample for periodic comparison so changes in the grader do not silently change reporting. Regrade the baseline and candidate with the same corrected reference and rubric before announcing an improvement. If historical reports used a different reference set, preserve their labels and state what changed when reporting the new result.

For the agent version of Guide, a reference may describe an outcome rather than a particular sequence of read-only tool calls. If two authorized lookup routes return the same current evidence, use the requested outcome and any real constraints to judge them. Required approval, forbidden data access, or an irreversible side effect are process constraints worth checking independently against the execution record.

## 6.4.4.4 Try it when the score is correct for the wrong reason

A model judge gives full credit to “A shift supervisor approves Saturday entry,” because it finds supporting text for that sentence. The badge duration is missing. Is this a grading failure, a bad answer, or both?

**Worked answer.** The sentence earns full faithfulness under the claim-level definition. The answer still fails completeness. If the dashboard presents the faithfulness score as overall success, fix the evaluation contract as well as the answer. Add a criterion for both required facts and retain a separate support criterion. That reviewed distinction becomes part of the regression case.

## Sources

- OpenAI. Held-out reference examples, human calibration, and rubric-based automated scoring. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- Zheng et al., NeurIPS (2023). Empirical analysis of order, verbosity, and other biases in model judging. [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685)
- Ragas documentation. Faithfulness as support for the claims the answer actually states. [Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)

Verified on: 2026-12-28
