<a id="topic-6-3-29"></a>
# 6.3.29 Inconsistent answers to similar questions

Two Acme employees ask the same policy question in different words. Guide gives one a seven-day validity period and the other thirty days. Before treating all variation as model randomness, determine whether the users asked for the same decision under the same policy conditions.

## 6.3.29.1 Compare meaning, evidence, and the final answer separately

Normalize the comparison by tenant, role, date, current revision, conversation state, and tool data. If one employee asks about contractors while the other asks about staff, a correct policy can give different results. If the questions are equivalent, compare what each retriever returned and what the model actually received. In the fixture, one phrasing retrieves the contractor rule. A synonym in the other phrasing promotes the general employee policy. Holding the authorized contractor passage fixed makes both phrasing variants answer seven days in the controlled comparison. That shifts the first fix to retrieval. If fixed evidence still produces incompatible claims across runs, investigate generation, output checks, and prompt or model versions.

## 6.3.29.2 Define consistency at the level the user cares about

Give employees the approved source or a checked rule lookup while the affected phrasing class is repaired. Add reviewed pairs of meaning-equivalent questions and versions that differ on one important qualifier. Score the final factual decision and citations, with repeated trials on fragile cases. Distinguish consistency across paraphrases from correctness against the policy. A system can return the same wrong value every time. Improve role-aware retrieval or preserve the qualifier in search rewriting, then verify recall and answer quality for both paraphrases and true contrast cases.

## 6.3.29.3 Try it with two authorized versions

The questions are identical except for the effective date. Guide returns two different durations. How should the evaluation count them?

**Worked answer.** Look up the authoritative revision effective on each date. Expect different answers if the policy changed and both revisions are authorized for their contexts. Changing the date is a contrast case. Rewording a question while holding its date fixed is a consistency case.

## Sources

- OpenAI. Separating context quality from answer behavior when investigating inconsistent results. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy)
- OpenAI. Task-specific regression cases and ongoing evaluation of nondeterministic outputs. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)

Verified on: 2026-12-28
