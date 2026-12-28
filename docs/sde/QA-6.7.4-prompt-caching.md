<a id="topic-6-7-4"></a>
# 6.7.4 Prompt caching

Every Guide call begins with the same instructions for answering policy questions. The next employee needs a fresh answer, but the model keeps processing the same opening instructions and tool definitions. Can Guide avoid that repeated work while still letting the answer depend on the current question and its authorized sources?

## 6.7.4.1 Find the shared beginning

A **prefix** is the beginning of an ordered sequence. **Prompt caching** reuses intermediate model state for a matching prefix. When a model processes the input, it computes attention state used to relate later tokens to earlier tokens. OpenAI's prompt cache saves this **key-value state**, intermediate tensors the model can consult when processing later input and generating output. On a hit the model can reuse that prefix work. It still processes the new suffix and generates a response for the current request.

Consider two request layouts for Guide. In the first, a request ID changes before the long reusable block. In the second, the application keeps the request ID in telemetry unless the model genuinely needs it. Stable instructions and tool definitions can now precede the variable question and retrieved excerpts.

```text
Old  A: [ID 17][stable rules and tools][question A]
     B: [ID 18][stable rules and tools][question B]

New  A: [stable rules and tools][question A][evidence A]
     B: [stable rules and tools][question B][evidence B]
```

Prefix reuse depends on the input as rendered by the provider. A changed tool schema, tool order, model, or relevant setting can change the reusable part even if the visible question stays the same. Some providers and models also require a minimum cacheable length or an eligible **breakpoint**, a boundary where a prefix can be written or reused. OpenAI currently documents a 1,024-token minimum for GPT-5.6 and later, excluding OpenAI-provided hidden system content for that eligibility check. Treat model and configuration details as things to verify before instrumenting.

The cache reuses computation after Guide sends an authorized request. It cannot make an old policy current or make an ineligible passage safe to send. Guide still enforces current permissions and checks the applicable source revision. Verify the provider's data and retention settings for your deployment before choosing which text to make reusable.

## 6.7.4.2 Separate first-write and later-read costs

Use [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3)'s illustrative rates. Assume four requests reuse a 1,200-token eligible prefix. Each would pay $0.00240 for that prefix at the ordinary rate. Without a cache the four prefixes cost $0.00960. Suppose the first request writes the whole prefix at $2.50 per million, and the other three each read it at $0.20 per million. The write costs $0.00300 and each read $0.00024, for a prefix total of $0.00372.

If the four requests never share an eligible entry and each writes the same quantity, the prefix total instead reaches $0.01200. The cache-write rate is the rate applied to those written tokens in this pricing model. There is no second ordinary-input charge on the same tokens. Keep suffix input and output charges in the total workflow comparison. The prefix saving above does not affect the output rate.

OpenAI's guide describes explicit and automatic caching behavior for supported models, and separately priced write lifetimes for supported newer models. A longer written lifetime buys more opportunity for a hit at a higher first-write rate. It can still fail to deliver a compute-latency benefit on a specific request. Use the settings your model supports, measure actual read and write counts, and compare against a representative cold run before estimating savings.

## 6.7.4.3 Measure how much input was reused

For the four requests above, assume each has 1,500 input tokens in all. Three requests have some cached input, so the **request hit fraction** is 75%. The **token hit fraction** is `3,600 / 6,000 = 60%`. Those fractions answer different questions. The billed token quantities drive the estimate. Separate the model and effective tier, compare total input, writes, reads, and output, then compare time to first content and time to complete. Evaluate reordered prompts for answer quality. Holding more prefix fixed can reduce repeated processing and also preserve instructions that need to change for some questions.

## 6.7.4.4 Try it when the longer write gets one hit

Suppose a different Guide prefix is reused once during a longer retention period. It has the same 1,200 tokens, and the fictional long-write rate is $5 per million. Is the prefix cheaper than processing it twice at the ordinary rate?

**Worked answer.** The write costs $0.00600 and the read $0.00024, for $0.00624. Two ordinary passes would cost $0.00480. With a third request that fully hits the same prefix, the cache cost would be $0.00648 versus $0.00720 ordinary. Count the reuse that actually happens. [6.7.5](QA-6.7.5-model-routing.md#topic-6-7-5) examines another cost lever, choosing which model does the work.

## Sources

- [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) documents prefix matching, breakpoints, eligibility, cache lifetime, and read/write usage.
- [OpenAI Data Controls](https://developers.openai.com/api/docs/guides/your-data) describes data retention and processing settings.
- [OpenAI Latency Optimization](https://developers.openai.com/api/docs/guides/latency-optimization) describes measuring time to first token, completion, and token usage alongside latency.

Verified on: 2026-12-28
