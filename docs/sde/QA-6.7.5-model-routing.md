<a id="topic-6-7-5"></a>
# 6.7.5 Model routing

Guide uses the same model to look up one badge duration and to reconcile two current policy documents for a weekend review. A cheaper model handles the simple lookup in rehearsal. On the second task it sometimes treats the employee and contractor rules as interchangeable. Can Guide send it the work it handles well without asking it to decide whether its own answers should be trusted?

## 6.7.5.1 Use evidence available before generation

**Model routing** chooses a model for a request or step. Guide starts with features it can verify before a model answers. For a single authorized policy field with one applicable source and a constrained output, it sends the question to its lower-cost candidate. For conflicting sources, multi-part answers, or a workflow with an approval boundary, it uses the model evaluated for that higher-risk task, asks a clarifying question, or invokes a deterministic rule where one exists. Every route uses the same authoritative permission checks. An expensive model still cannot recover a fact absent from its context.

A router can be a deterministic rule, a classifier trained on examples, or another model. For the learned versions, evaluate misrouting on representative request types, including newly common types. A model's claim that it is “very confident” establishes little by itself. Check whether it actually preserved the required values, cited applicable evidence, and followed supported actions. Measure how often safe requests are sent to the expensive route and how often difficult requests are sent to the cheaper one. Those errors have different costs.

## 6.7.5.2 Follow the money when one question calls two models

A **cascade** tries one model first and escalates to another if the first result fails a check. Unlike upfront routing, a cascade spends money on both calls for escalated requests. For one thousand equivalent questions, assume the lower-cost call averages $0.001 and the higher-cost call $0.004, and a router or validator adds $0.0002 per question in its respective setup. These fictional figures include the typical tokens under each route. Each alternative below sends at most one call to the higher-cost model.

| Policy | Use of the higher-cost model | Modeled spend |
| --- | --- | ---: |
| One high-cost call for every request | 1,000 direct calls | $4.00 |
| Route upfront | 250 direct calls, with 750 lower-cost calls for other questions | $1.95 |
| Try the cheaper call first, then validate | 250 second calls, after 1,000 first calls | $2.20 |

The first routing estimate is `750 × $0.001 + 250 × $0.004 + $0.20`. The cascade pays for the additional 250 first attempts, adding $0.25 at this escalation fraction. At an escalation fraction `r`, expected cascade cost is `0.001 + 0.0002 + r × 0.004` per request. It costs less than the direct high-cost route only when `r < 0.70` under these assumptions. An extra validation call, different prompt sizes, repeated tool use, and cache hit rates can all move that boundary.

Latency follows the same path. If the first attempt takes 1.4 seconds, validation takes 0.1, and the second attempt takes 2.7, an escalated request spends 4.2 seconds in those serial stages. An average can hide that tail. If Guide has already streamed the first answer, it cannot take those words back while escalating. Validate before delivery where the second route depends on the first answer. When the first path can write state, validate before writes and reconcile any earlier attempt before permitting another one.

## 6.7.5.3 Test the routing policy as a system change

Use the same held-out requests and authorized evidence to compare the current route, the proposed direct router, and a cascade if it fits the task. Check first-route selection, escalation rate, quality by task, completion and latency, and cost per successful workflow. [6.6.6](QA-6.6.6-gating-prompt-and-model-changes.md#topic-6-6-6) shows how a gain in ordinary cases can fail a sensitive-case gate. In the live rollout, watch for a changing request mix, the expensive route's remaining quota, and validator misses. If the first route times out, start a second call only when the remaining deadline and workflow budget allow it.

## 6.7.5.4 Try it when escalations reach 80%

A new customer routinely asks comparisons across several sites. Now the cascade escalates 80% of requests at the same assumed rates. What should Guide check before moving traffic?

**Worked answer.** The model and validator cost becomes `$0.001 + $0.0002 + 0.80 × $0.004 = $0.0044` per question. This exceeds $0.004 for a direct high-cost call, and repeated work can lengthen the tail. If the multi-site comparison is recognizable up front, direct it to a route evaluated for that task. Inspect why the first route fails. If it never sees a necessary site rule, changing models leaves the retrieval problem in place. [6.7.6](QA-6.7.6-context-trimming-and-reranking.md#topic-6-7-6) follows the cost and quality of that context.

## Sources

- [Ong et al., RouteLLM](https://arxiv.org/abs/2406.18665) evaluates routing queries between models to trade off cost and response quality.
- [Chen, Zaharia, and Zou, FrugalGPT](https://arxiv.org/abs/2305.05176) studies model cascades and other inference cost levers.
- [OpenAI Latency Optimization](https://developers.openai.com/api/docs/guides/latency-optimization) discusses choosing models against task quality and measuring latency through all stages.

Verified on: 2026-12-28
