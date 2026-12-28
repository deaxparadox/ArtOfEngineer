<a id="topic-6-7-10"></a>
# 6.7.10 Explain optimization trade-offs and check live pricing

Guide can reduce model spend by routing routine questions, reusing stable prompt prefixes, or sending handbook preparation to batch. The team has three attractive percentages in its proposal. Finance asks what dollar amounts those percentages apply to. The policy owner asks what happens when a cheaper answer sends a contractor to the wrong approver. The proposal needs a comparable workload, a dated price sheet, and a decision rule.

## 6.7.10.1 Read the correct row of the price sheet

The following public OpenAI API prices were checked on December 28, 2026. Prices are US dollars per million tokens for **Short** text requests in the listed tiers. The current price sheet uses Short through 272,000 input tokens for these rows, including cached input. When a request crosses that boundary, the published Long rates apply to all its input and output tokens. The rows below use the published base rates without account discounts or add-ons.

| Model and processing tier | Ordinary input | Cached input read | 30-minute cache write | Output |
| --- | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol`, Standard | $2.00 | $0.10 | $2.50 | $10.00 |
| `gpt-6-luna`, Standard | $0.10 | $0.01 | $0.125 | $0.50 |
| `gpt-6.2-sol`, Batch | $1.00 | $0.05 | $1.25 | $5.00 |

Capture the model identifier, actual processing tier, token bracket, currency, cache mode, and date when you build a forecast. Check applicable account terms, regional processing or other premiums, tool and storage fees, and whether the selected model supports the planned delivery window. The model name alone cannot identify the price. Even the same public price sheet can list a lower rate for work that waits and a higher one for faster processing.

## 6.7.10.2 Apply the rates to mutually exclusive quantities

Take a synthetic 2,000-input-token Guide request with 1,200 cached reads, 800 ordinary input tokens, and 300 total output tokens. The output count includes any reasoning the provider classifies as output. Using the Standard Sol row, the model charge in millionths of a dollar is:

```text
ordinary input   800 x  2.00 = 1600
cached reads    1200 x  0.10 =  120
output           300 x 10.00 = 3000
total                          4720
```

That is $0.00472. The same assumed counts using Standard Luna cost $0.000242. Holding these counts fixed isolates the price effect. A real model can generate different quantities, and a change in model, tier, or prompt can alter cache reuse. With 2,000 ordinary input tokens and no cached reads or writes, the same 300 output tokens cost $0.00700 on Standard Sol or $0.00350 on Batch Sol. Compare those two equivalent cold workloads when estimating the Batch discount. An interactive request with an eight-second objective cannot simply be moved into a 24-hour processing window.

Measure calls that retry, terminate early, or use external tools. Under [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3)'s ledger, add all the spent amounts at the same workload boundary, then divide by the number of useful results. Scale a forecast using the expected workload mix and measured usage distribution. An assumed average call size describes this calculation. Your invoice also includes the effects of actual cache writes, token brackets, and usage outside any one question.

## 6.7.10.3 Make the optimization proposal auditable

Suppose 1,000 comparable live questions all incur the warm Standard Sol charge in the first calculation. Model token cost is $4.72. Under a hypothetical direct router, 700 take the warm Luna path and 300 stay on Sol. The same calculation gives `700 × $0.000242 + 300 × $0.00472 = $1.5854`. That leaves $3.1346 of modeled headroom for routing overhead, changes in token usage, and retries before the modeled token savings vanish. There is no measured quality or latency result in those dollar figures.

Run the paired comparison from [6.6.6](QA-6.6.6-gating-prompt-and-model-changes.md#topic-6-6-6). Check that permission-sensitive cases and approvals still pass. Measure p95 or p99 latency, the duration at the 95th or 99th percentile, and check the timely-success fraction so fast failures cannot make the comparison look better. Check cost per useful completed question and the distribution of expensive retries. If the router fails the quality gate, examine which requests it misrouted. [Context trimming](QA-6.7.6-context-trimming-and-reranking.md#topic-6-7-6) may remove irrelevant work without changing the model. Background preparation can have its own Batch comparison. Apply combined changes to the revised ledger to avoid crediting two optimizations for the same avoided work.

Before presenting the estimate, reopen the official pricing source and compare the selected rows with actual usage and invoice categories. Put the date and assumptions on the worksheet. If current billing disagrees, reconcile the model, tier, token buckets, and any separately metered tools before declaring that an optimization missed its target.

## 6.7.10.4 Try it when the first request has to write the cache

Take the Standard Sol call in the worked example. This time it writes the 1,200-token prefix with 30-minute retention, reads none of it from the cache, and leaves ordinary input and output unchanged. What does the model charge become?

**Worked answer.** The ordinary 800 tokens still cost $0.00160 and the 300 generated tokens cost $0.00300. The write costs `1,200 × $2.50 / 1,000,000 = $0.00300`. The total is $0.00760. Compared with $0.00700 for entirely ordinary input, this first call costs $0.00060 extra. A later full hit on this prefix can repay that cost. Account for how often that later hit occurs.

Guide's bill changes when the work changes, the rate changes, or both. Trace each saving to work the system actually avoided, then check that the same users still get the result their task requires.

## Sources

- [OpenAI API Pricing](https://developers.openai.com/api/docs/pricing), checked December 28, 2026, lists Standard and Batch token rates, context brackets, and applicable premiums.
- [OpenAI, GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) identifies the model and its Standard pricing and supported settings.
- [OpenAI, GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) identifies the lower-cost candidate and its Standard pricing and supported settings.
- [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) explains how to account for ordinary input, reads, and writes.

Verified on: 2026-12-28
