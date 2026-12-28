<a id="topic-6-7-2"></a>
# 6.7.2 Rightsizing and caching

Guide's six API replicas cost $480 for the example window in [6.7.1](QA-6.7.1-backend-cost.md#topic-6-7-1). Average CPU usage is low and the database sees the same handbook excerpts fetched all day. The team proposes reducing the fleet and adding a cache at the same time. What happens at the morning peak if the cache starts empty and one replica is unavailable?

## 6.7.2.1 Size for the work the surviving replicas must do

**Rightsizing** chooses the amount and type of capacity that can serve the required workload at acceptable cost. Start with a likely bottleneck. If memory fills when streams stay open, reducing memory because average CPU is low can force restarts. If the queue to a shared model pool is already full, adding API replicas can increase waiting without creating any more model capacity. [6.5.5](QA-6.5.5-red-vs-use.md#topic-6-5-5) explains how to relate the user symptom to the resource under pressure.

Replay a representative peak, including long questions, active streams, and the agreed failure scenario. Use the same arrival pattern so queues and admission limits face comparable demand. Keep a steady enough hold to observe memory growth and database connection use. In this illustrative sizing exercise, a replica costs $80 per window and the table reports the fraction of eligible attempts completed successfully within eight seconds. The short rehearsal criterion is at least 95% timely success under both conditions. It is an engineering check with synthetic figures, separate from the production objective in [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9).

| Replicas | Cost per window | Peak timely success | Peak with one replica unavailable |
| ---: | ---: | ---: | ---: |
| 6 | $480 | 99% | 98% |
| 5 | $400 | 98% | 96% |
| 4 | $320 | 96% | 90% |

Four looks fine until one leaves service. Five preserves the tested failure margin and costs $80 less at these rates. Check the actual purchasing agreement. Reducing assigned consumption can free capacity for another workload while an existing commitment continues to be billed. The size change should also leave enough time for scale-up and initialization during a burst.

## 6.7.2.2 Ask what repeated reads are actually costing

Guide often reads the same immutable passage from the same handbook revision. A **cache hit** uses a previously stored result. A **miss** still performs the underlying read. Use the versioned identity from [5.3.4](QA-5.3.4-caching-layers-eviction-and-invalidation.md#topic-5-3-4). Enforce current authorization and locate the effective revision before using its cached text. A bounded cache handles storage and expiry. It cannot decide who is entitled to the content or which revision currently applies.

Suppose 400,000 reads are eligible for reuse and a pilot estimates a 60% hit fraction. If each one of those 240,000 avoided reads removes $0.0004 of combined variable database and transfer work, the gross saving is $96 per window. A cache with $72 of incremental cost leaves $24 of expected savings. All rates are hypothetical. This calculation only credits costs that change with the read. If the database charge is entirely provisioned, the cache can improve latency and defer an upgrade while leaving the near-term bill unchanged.

The model's break-even point is `72 / (400,000 × 0.0004) = 45%` hits. In a production estimate include what it costs to fill and run the cache, plus any new network hop. Look for hits on costly reads. A high hit rate on tiny passages may matter less than a smaller hit rate on expensive transfers.

## 6.7.2.3 Rehearse an empty cache before taking capacity away

After a deployment or invalidation, hot keys can miss together. This is a **cache stampede**, a burst of duplicate fills for the same absent item. Test the cache-empty path at peak with the proposed fleet size. Coalesce fills by safe key where appropriate, bound the number of concurrent origin reads, and retain a clear overload response. The queue should stay within its delay budget even when the normal hit fraction disappears. [4.5.4](QA-4.5.4-cache-stampede.md#topic-4-5-4) walks through the concurrency mechanism.

Measure the sizing change and the cache separately before combining them. When lower database load justifies a cheaper provisioned tier, apply the new tier's pricing to the combined plan. Crediting the same reduction once as per-read savings and again as released capacity can overstate the result.

## 6.7.2.4 Try it when the hit rate falls

A new customer reads a much wider set of passages. The hit fraction drops to 35% at the same eligible read count. What happens to the cache's financial case?

**Worked answer.** The cache now avoids 140,000 reads worth $56 under the variable cost assumptions. Its $72 cost exceeds that saving by $16. It may still be worth keeping if the latency gain serves a product objective. Check the economics and the user outcomes before deciding. [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3) carries the same cost-per-operation reasoning into model usage.

## Sources

- [AWS Compute Optimizer, Viewing EC2 Instance Recommendations](https://docs.aws.amazon.com/compute-optimizer/latest/ug/view-ec2-recommendations.html) describes resource utilization, performance risk, and estimated savings.
- [Microsoft Azure Architecture Center, Cache-Aside Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside) describes cache hits, origin reads, expiry, and stale data.
- [Microsoft Learn, Unit Economics](https://learn.microsoft.com/en-us/cloud-computing/finops/framework/quantify/unit-economics) discusses the link between usage, cost, and delivered work.

Verified on: 2026-12-28
