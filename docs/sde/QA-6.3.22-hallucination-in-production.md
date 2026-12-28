<a id="topic-6-3-22"></a>
# 6.3.22 Hallucination in production

Guide tells employees that Acme's expense policy reimburses a $300 desk purchase. The published policy lists no fixed cap and routes requests to approval. The fabricated number has already appeared in several answers. A **hallucination** here means a confidently stated claim without support from the authoritative policy. What do you do for people who may already have acted on it?

## 6.3.22.1 Scope the unsupported claim and its consequences

Check the exact answer and its source revision against the authoritative policy. Identify which route, prompt version, model, and saved context produced it. Check whether the claim was displayed to a user or fed into a downstream decision. In this scenario it was displayed, and you can trace which responses contained the number. If the policy itself contained that number in an obsolete revision, investigate retrieval freshness first. If the approved input supplied no cap and the answer still introduced one, investigate answer generation or a post-processing template that added the value.

## 6.3.22.2 Contain exposure and correct the record

Hold automatic answers for the affected policy question and direct users to the approved text and review process. Invalidate affected cached answers. Give the policy owner the scope and an evidence-based description so they can issue a correction to exposed employees or isolate affected downstream decisions. Keep incident records restricted to authorized responders. A model swap alone would leave the old answers and their consequences in place.

The durable change in the exercise is an evidence requirement for amounts and deadlines. Guide emits a reviewed value only when the current policy supports it. If the evidence is silent or conflicting, route to a clear insufficient-evidence outcome. Verify that policy amounts are correct when present, that unsupported amounts are withheld, and that legitimate review instructions are still returned. Add the observed incident to an evaluation set and monitor supported claims rather than counting links alone. [6.3.18](QA-6.3.18-rag-right-chunks-wrong-answer.md#topic-6-3-18) focuses on diagnosing the generation boundary.

## 6.3.22.3 Try it when users saw a partial correction

The model corrects itself at the end of a stream, but people could already see the unsupported amount. Does final-response accuracy cover the incident?

**Worked answer.** It covers only the final response as scored. Check what was visible and when. For values that must be verified before use, buffer or withhold the specific claim until the evidence check completes, and include the streaming surface in the evaluation.

## Sources

- NIST AI 600-1 (2024). Confabulation risk, provenance, and ongoing output verification. [Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)
- OpenAI. Testing root causes on fixed inputs and verifying factual behavior. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy)

Verified on: 2026-12-28
