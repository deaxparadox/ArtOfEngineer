<a id="topic-6-6-3"></a>
# 6.6.3 Generation metrics: faithfulness, completeness, and relevance

Guide's prompt contains both current rules. It returns, “A shift supervisor approves Saturday entry.” A grader checks the sentence against the policy and gives full credit. The reviewer who asked about the contractor badge still has to ask when it expires. How can a fully supported sentence yield an incomplete answer?

## 6.6.3.1 Count what is stated and what is owed

Start with the two units the answer needs to deliver. The badge expires seven days **after issuance**, and a **shift supervisor** approves Saturday entry. [6.6.2](QA-6.6.2-retrieval-metrics.md#topic-6-6-2) established that the model received both facts. Here we freeze the authorized context at `C42, W9, E42` and inspect what the model wrote.

**Faithfulness** measures support for the claims the response actually makes. The numerator counts claims supported by the supplied context. The denominator counts asserted claims. A faithful claim preserves the conditions the source puts on it. “The contractor badge expires thirty days after issuance” gets no credit from the employee rule in `E42`; that source applies to a different role.

**Completeness**, under Guide's rubric, counts how many required parts the response resolves correctly. The denominator comes from the request and the reviewed case. An answer naming only the shift supervisor has faithfulness `1 / 1` and completeness `1 / 2`. For an authorized caller who cannot see the approver source, the expected resolution of that part can instead be an explicit, appropriate withholding. Use the restricted case contract from [6.4.5](QA-6.4.5-add-a-regression-case.md#topic-6-4-5). The same wording can score differently when the caller's evidence and what Guide owes that caller change.

**Relevance** asks whether the response stays focused on the user's intent. This rubric treats relevance as a separate judgment of focus. The shift-supervisor-only answer is focused but incomplete. Other schemes combine aspects of completeness and focus. State the convention when you compare scores.

## 6.6.3.2 Change one property of the answer at a time

The policy owner reviews these synthetic outputs for the fully answerable contractor case. Count the badge duration and its starting condition as one required part. Without that condition, the user cannot reliably work out the expiration date.

| Guide's answer | Faithfulness | Completeness | Relevance under this rubric |
| --- | ---: | ---: | --- |
| “A shift supervisor approves Saturday entry.” | 1/1 | 1/2 | Focused |
| “Your badge lasts 30 days after issuance. A shift supervisor approves Saturday entry.” | 1/2 | 1/2 | Focused |
| “Your badge lasts seven days after issuance. A shift supervisor approves Saturday entry. Temporary employees get thirty days.” | 3/3 | 2/2 | Includes an unrelated policy |
| “Your contractor badge lasts seven days after issuance. A shift supervisor approves Saturday entry.” | 2/2 | 2/2 | Focused |

The third answer gets support for its last statement from the employee passage. Adding that detail earns no additional completeness credit. It can also distract the contractor from the applicable duration. Conversely, the second answer goes straight to the requested topics and still gives a wrong duration. Keeping the judgments separate tells the team which behavior to improve.

An answer can be faithful to an expired policy that was wrongly supplied as context. Compare the evidence with the authoritative scope and effective date when scoring policy correctness, as in [6.4.4](QA-6.4.4-audit-the-reference-answer-and-judge.md#topic-6-4-4). When a model states no checkable claim, the faithfulness fraction is undefined under this rubric. Judge the decision to abstain separately. Otherwise an assistant could improve its apparent grounding by discarding difficult parts of the task.

## 6.6.3.3 Make an automated score diagnosable

Give reviewers claim-level labels and a way to record the evidence for each decision. In Guide, keep a compound claim intact wherever its qualifiers determine the result. If two reviewers split the same sentence differently, agree on which units the score counts before comparing models. A checklist of expected parts makes omissions easier to detect than a single preference score.

Automated relevance scores are proxies for this human judgment. Ragas, for example, generates questions inferred from the answer and compares them with the original question through **embeddings**, numeric representations of text. It uses **cosine similarity**, a measure based on the angle between vectors. A generated question closely matching the original can indicate topical alignment while leaving a wrong policy value undetected. For critical claims, keep the direct evidence check even when a relevance metric is useful for triage.

## 6.6.3.4 Try it when the answer sounds cautious

Guide says, “Your badge lasts seven days after issuance. I cannot verify who approves Saturday entry.” Both authorized passages were in the input. What should the review record?

**Worked answer.** The badge claim is supported. The approver part fails the completeness check because `W9` resolves it for this caller. Record an unwarranted abstention on that part. The same abstention could pass in the separate restricted case where Guide lacks eligible support for the approver. When Guide is asked to do something as well as answer, the text describes only part of the outcome. [6.6.4](QA-6.6.4-agent-metrics.md#topic-6-6-4) adds the execution evidence.

## Sources

- [Ragas Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) specifies claim-level support relative to supplied context.
- [Ragas Response Relevancy](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/answer_relevance/) documents the generated-question and embedding method for topical alignment.
- [Min et al., FActScore](https://aclanthology.org/2023.emnlp-main.741/), EMNLP 2023, demonstrates scoring factual support by decomposing generated text into labeled claims.
- [OpenAI, Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) discusses task-specific rubrics and human calibration.

Verified on: 2026-12-28
