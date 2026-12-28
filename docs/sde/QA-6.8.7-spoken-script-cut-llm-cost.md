<a id="topic-6-8-7"></a>
# 6.8.7 Practice a 90-second spoken script: cut LLM cost

An interviewer asks, “Guide's model bill has gone up. How would you reduce it?” Decide what the bill buys before proposing a smaller large language model, or LLM. In [6.3.21](QA-6.3.21-planner-agent-cost-increases-tenfold.md#topic-6-3-21), a planner adds eight candidate reviews to a task that often needs one answer call. Use that scenario to make your first check concrete.

## 6.8.7.1 Spoken answer

> I’d compare cost per attempted workflow and cost per useful completed workflow for the same request mix. I’d join each model attempt to its user request and separate input, cached reads and writes, output, and tool charges. Failed attempts and retries still belong in the spend. I’d check the actual model, processing tier, and current rates before claiming a saving.
>
> If the extra spend comes from eight reviews of similar passages, I’d reduce that repeated work first. I’d rank a bounded candidate set, retain the authorized evidence needed for each part, and reserve enough budget to finish the answer. Then I’d test a cheaper route for routine questions and measure how often it still needs the expensive model. I’d reserve batch for jobs where waiting is acceptable.
>
> On the same reviewed cases, I’d compare grounded and complete answers, permission failures, tail latency, and total cost per useful result. I’d try the smallest passing change in a limited rollout, check real usage and quality, and pause if a sensitive category regresses. That tells me what useful work the lower bill still buys.

## 6.8.7.2 Rehearse the counterexample

**Tail latency** measures the slower part of the duration distribution. If your answer claims faster or cheaper results, explain how failures and escalations remain visible in the comparison. Use [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3) for the ledger and [6.7.10](QA-6.7.10-optimization-trade-offs-and-live-pricing.md#topic-6-7-10) for a dated price-sheet example.

**Try it.** The interviewer says the smaller model lowered total spend by 20%, while the count of useful answers fell by 30% on the same workload. How do you respond?

**Worked answer.** Relative cost per useful result is `0.80 / 0.70`, about 1.14 times the earlier cost. The new variant spends less in total and buys fewer useful results per dollar. Look at where the failures concentrate. If the smaller model does well on routine lookups, test routing it only there and verify that escalation does not erase the saving. [6.8.8](QA-6.8.8-spoken-script-evaluate-rag.md#topic-6-8-8) rehearses the evaluation behind that decision.

## Sources

- [OpenAI Cost Optimization](https://developers.openai.com/api/docs/guides/cost-optimization) describes reducing model calls and tokens, choosing models, and scheduling work that can wait.
- [OpenAI API Pricing](https://developers.openai.com/api/docs/pricing) documents pricing by model, processing tier, and meter.
- [OpenAI Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) explains task-specific metrics and continuous evaluation.

Verified on: 2026-12-28
