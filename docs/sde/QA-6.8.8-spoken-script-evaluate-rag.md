<a id="topic-6-8-8"></a>
# 6.8.8 Practice a 90-second spoken script: evaluate this RAG app

An interviewer hands you Guide's policy assistant and asks, “How do you know retrieval-augmented generation works?” In the local LangGraph exercise, the sources establish badge duration and weekend approval independently. The deterministic renderer gives you controlled examples of how evidence disappears. A real model needs a reviewed evaluation that exercises the same boundaries.

## 6.8.8.1 Spoken answer

> I’d start with the job users need done. A contractor wants the right badge duration and Saturday approver for their site and policy date. I’d collect representative questions with reviewed answers and permitted source revisions. I’d include missing evidence, conflicting revisions, and restricted callers, and keep a held-out set for comparisons.
>
> I’d score the stages separately. For retrieval, I’d check which required evidence reached the final context. If both passages arrived and the answer names only the approver, retrieval covered the question and the answer is incomplete. I’d also check that each claim is supported by current applicable evidence and that Guide withholds what the caller cannot verify.
>
> I’d compare the baseline and one change on the same cases. A model grader can flag cases for review, so I’d measure its misses against human labels and keep deterministic checks for source access. I’d inspect results by task and failure type alongside latency and cost. I’d gate the rollout on those criteria, then review a sample of current requests and turn confirmed failures into regression cases.

## 6.8.8.2 Rehearse why your measures change the decision

**Context recall** counts how much required evidence reached the model. **Faithfulness** checks support for the claims actually stated. **Completeness** asks whether the answer resolved the requested parts. The example in the spoken answer is useful because two different scores are justified by the same observed case. See [6.6.2](QA-6.6.2-retrieval-metrics.md#topic-6-6-2) and [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3) for the exact denominators.

**Try it.** A new model earns full faithfulness by returning just one cited sentence on every two-part question. What would you tell the interviewer?

**Worked answer.** Keep the grounding result and check the missing parts against the reference. Count justified withholding separately when the approver evidence is unavailable to that caller. Then replay both models with the same authorized context and assess omissions alongside unsupported claims. The quality gate should require a useful answer for the specific case.

The best rehearsal starts with evidence you can trace. If you can name the signal that changes your decision and the check that proves recovery, you can adapt the answer when the interviewer changes the scenario.

## Sources

- [OpenAI Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) describes held-out cases, task criteria, reviewer calibration, and continuous evaluation.
- [Ragas Context Recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/) defines how to measure evidence coverage.
- [Ragas Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) evaluates the support for claims in the generated response.

Verified on: 2026-12-28
