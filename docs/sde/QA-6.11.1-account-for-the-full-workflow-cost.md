<a id="topic-6-11-1"></a>
# 6.11.1 Include ingestion/re-indexing, embeddings, rerankers, failed/retried calls, tools, storage and idle capacity

Guide's team wants to know what it spent serving Acme's Saturday access questions and similar policy lookups. The first report says $24 for one day. That is the model generator's total. On the same day, the team rebuilt part of its policy index, verified some cases with a separate policy tool, and kept extra workers warm for a weekend spike. Those costs show up in different places. Which ones belong to the same service, and how can the team tell whether it counted them all?

## 6.11.1.1 Follow what happened before and after the model call

The receipt rollup in [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3) gives each charged call a unique attempt ID and joins it to the workflow. Use that rollup as the first input. A request can fail after a billable call. A successful retry can then add another billed call under the same original workflow. Put each priced generation attempt in exactly one group. In this teaching day, completed first attempts cost $15, failed first attempts cost $3, and all later attempts cost $6. Later attempts include both successful and failed retries. That accounts for the $24 figure without charging any individual call twice.

At an earlier step, Guide creates a numerical representation of the question for search. This **query embedding** is metered separately. A **reranker**, introduced in [6.7.6](QA-6.7.6-context-trimming-and-reranking.md#topic-6-7-6), reorders the retrieved excerpts before Guide decides which ones enter context. The policy lookup tool on some paths has its own charge. Join these records to the same workflow when IDs are available. If a call receipt is delayed or lost, keep a pending usage entry until the provider export or another authoritative record resolves it. A charge already included in a provider total stays in the same total when its application trace arrives. The trace improves attribution.

In the fictional day, query embeddings add $2, reranking adds $3, and separately metered tools add $3. So $32 is directly attributable to serving the day's questions. There is still a cost to keep `C42` and `W9` ready for those lookups.

## 6.11.1.2 Account for the corpus and the capacity it needs

**Ingestion** reads and prepares source material by extracting text and dividing it into usable passages. The ingestion job computes **document embeddings**, the vectors stored or indexed for later similarity search. A policy change can require updating one group of passages. A changed embedding model or index layout can require a broader **re-index**, which builds or updates the structures used by search. Tag that work by job and corpus version. Query embedding charges belong to requests. Document embedding charges belong to maintaining the corpus. During a migration, both old and new indexes may occupy storage until the move is verified. Record that overlap if it is charged. When reuse skips re-embedding unchanged text, confirm the reduction in measured input and billed work.

Guide's refresh work costs $4 for extraction and ingestion, $4 for document embeddings, and $1 for other index building work. In this fixture those three meters cover distinct resources. If the same workers paid through a compute bill performed the build, allocate the applicable worker cost into the build category. Adding a second estimate on top of the bill would count those workers twice. Record the full rebuild in the period it happened in this daily operational view. To forecast a typical period, model how often rebuilds recur and how much the ordinary updates cost. Keep the forecast and observed billing period visible in the comparison.

Some bills are shared. **Allocation** divides a confirmed cost among service owners using a stated rule. Guide holds half the storage measured by byte-hours, where one byte stored for one hour counts once. Under this example's common storage rate it receives half of the $4 pool. The team also provisioned 120 worker-hours at an illustrative $0.10 per hour. A worker-hour is one worker made available for one hour. Of the 80 busy hours, 60 ran Guide workloads and 20 served another application. Guide receives $6 of the $8 active pool. The 40 paid but unused hours are **idle capacity**. The services had agreed to reserve spare capacity in a 75-to-25 split, so Guide receives $3 of that $4 pool. Busy and idle costs sum to the original $12. If Guide used the spare time to meet a latency target, its value can be evaluated against the cost. If its requests become cheaper to run but the same capacity stays provisioned at the same price, the bill still includes those hours.

| Confirmed charges in the day | Billed slice | Guide share |
| --- | ---: | ---: |
| Generation, including failed first calls and retries | $24 | $24 |
| Query embeddings, rerankers, and separately metered tools | $8 | $8 |
| Ingestion, document embeddings, and other build work | $9 | $9 |
| Shared storage | $4 | $2 |
| Shared worker capacity, active | $8 | $6 |
| Shared worker capacity, idle | $4 | $3 |
| Charge awaiting service ownership | $2 | Pending |
| Total | $59 | $52 allocated so far |

## 6.11.1.3 Reconcile the bill before comparing services

Use an independent billing control total for the same scope, currency, and period. In the fixture the $59 control total covers a one-day slice of operating charges in US dollars, excluding taxes, payroll, and unrelated organizational costs. In a real account the usage day and the invoice period can differ. Reconcile an issued invoice against its billed costs, accounting for credits and corrections within that invoice's scope. For a service decision, you may also need an **effective cost** view that spreads prepaid commitments over the periods or usage they cover. A large upfront cash charge and its distributed cost describe the same purchase on two bases. Choose one basis for the service comparison and use the applicable billed view for invoice reconciliation. The synthetic example has no discounts, prepaid commitments, or billing corrections.

Once the input lines sum to the control total, preserve every amount through allocation. The known assignment is $52 to Guide, $5 to the other service, and $2 awaiting a decision. The last line represents a real reported charge with missing ownership. It differs from a missing receipt or line, which can prevent the input ledger from reconciling at all. Resolve the unknown owner from billing dimensions, resource tags, or job records. In the exercise it belongs to the other service. After review the cost view is $52 and $7. The original $59 stays the same. A preliminary report would show both the assigned and the pending amounts until that review finished.

## 6.11.1.4 Reproduce the allocation

The input contains normalized `Charge` records. Each known `guide_share` is an exact fraction. A full Guide charge uses `1`, a charge belonging wholly to the other service uses `0`, and `None` means ownership is unresolved. The example expects stable line IDs, including distinct IDs for active and idle portions of the worker bill. Both portions retain their relationship to the same invoice resource in the real ledger.

In the following fragment, the storage line has 400 cents and share `1/2`. `guide_cents` becomes 200 cents. The code adds it to the storage bucket and sends the other 200 cents to the other service. A `defaultdict(Fraction)` supplies a zero fraction for a category the first time it is updated. The full loop keeps the unresolved branch separate, above these lines.

```python
guide_cents = row.cents * row.guide_share
guide[row.category] += guide_cents
other += row.cents - guide_cents
```

Run `python code/6.11.1/cost_ledger.py` from `docs/sde` with Python 3.13. `Fraction` keeps fractional cents exact during allocation, and the sample uses whole cents in its final outputs. For rounded reports, reconcile any rounding difference explicitly. `replace` makes a new record with the reviewed share while preserving the original charge. The script exercises synthetic amounts and performs no metering or provider calls. [cost_ledger.py](code/6.11.1/cost_ledger.py)

```python file=cost_ledger.py
"""Reconcile and allocate a synthetic daily billing slice for Guide."""

from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Charge:
    line_id: str
    category: str
    cents: int
    guide_share: Fraction | None = Fraction(1)


def allocate(charges, billed_cents):
    if len({row.line_id for row in charges}) != len(charges):
        raise ValueError("duplicate billing line")
    if sum(row.cents for row in charges) != billed_cents:
        raise ValueError("line items disagree with billing control total")

    guide = defaultdict(Fraction)
    other = Fraction(0)
    unresolved = 0
    for row in charges:
        if row.guide_share is None:
            unresolved += row.cents
            continue
        if not 0 <= row.guide_share <= 1:
            raise ValueError("allocation share outside [0, 1]")
        guide_cents = row.cents * row.guide_share
        guide[row.category] += guide_cents
        other += row.cents - guide_cents
    return dict(guide), other, unresolved


def main():
    charges = (
        Charge("g1", "serving", 1500),  # completed first model attempts
        Charge("g2", "serving", 300),   # failed first model attempts
        Charge("g3", "serving", 600),   # subsequent model attempts
        Charge("q1", "serving", 200),   # query embeddings
        Charge("r1", "serving", 300),   # reranking
        Charge("t1", "serving", 300),   # separately metered tools
        Charge("i1", "refresh", 400),   # extraction and ingestion
        Charge("i2", "refresh", 400),   # document embeddings
        Charge("i3", "refresh", 100),   # remaining index build work
        Charge("s1", "storage", 400, Fraction(1, 2)),
        Charge("w1-active", "active workers", 800, Fraction(60, 80)),
        Charge("w1-idle", "idle workers", 400, Fraction(3, 4)),
        Charge("u1", "ownership pending", 200, None),
    )
    guide, other, unresolved = allocate(charges, 5900)
    assert guide == {"serving": 3200, "refresh": 900, "storage": 200,
                     "active workers": 600, "idle workers": 300}
    guide_total = sum(guide.values())
    assert (guide_total, other, unresolved) == (5200, 500, 200)
    assert guide_total + other + unresolved == 5900
    print(f"Cents: Guide={guide_total}, other={other}, unresolved={unresolved}")

    reviewed_row = replace(charges[-1], guide_share=Fraction(0))
    final, other, unresolved = allocate((*charges[:-1], reviewed_row), 5900)
    assert final.get("ownership pending", 0) == 0
    assert sum(final.values()) == guide_total
    assert (other, unresolved) == (700, 0)
    print(f"After review: Guide={sum(final.values())}, other={other}, unresolved={unresolved}")

    try:
        allocate(charges[:-1], 5900)
    except ValueError as error:
        assert str(error) == "line items disagree with billing control total"
    else:
        raise AssertionError("accepted an incomplete import")


if __name__ == "__main__":
    main()
```

The executed report shows `Guide=5200, other=500, unresolved=200` in cents, then `Guide=5200, other=700, unresolved=0` after review. Removing the unresolved line from the import instead makes the ledger disagree with its billing control total. In a service report, check amount, currency, source, and period together. A matching total alone can still hide two errors that cancel each other.

## 6.11.1.5 Try it when the workers get faster

Guide's optimization makes its workers busy for 50 hours instead of 60. The total paid capacity and the other service's 20 hours of work stay the same, and the reserve shares are unchanged. What happens to Guide's compute allocation and to the shared bill?

**Worked answer.** Guide's active allocation falls to $5. The remaining 50 idle hours cost $5, of which Guide receives $3.75. Its allocated compute cost falls from $9 to $8.75, and the shared bill stays at $12. Under this rule, some cost shifts to the other service's idle allocation. A cash saving requires changing what is paid for. The $52 baseline now gives the team a numerator for the next question. How many successful user tasks did that spend buy?

## Sources

- [Allocation](https://www.finops.org/framework/capabilities/allocation/). The FinOps Foundation describes allocating direct and shared costs using metadata and explicit distribution policies.
- [Billed Cost and Invoice Alignment](https://focus.finops.org/docs/specification/v1-3/features/billed-cost-and-invoice-alignment/). FinOps Open Cost and Usage Specification 1.3. Describes reconciling billed cost to payable invoice amounts on the correct scope.
- [Effective Cost](https://focus.finops.org/docs/specification/v1-3/columns/cost-and-usage/effective-cost/). FinOps Open Cost and Usage Specification 1.3. Explains amortization of prepaid purchases and why effective period cost can differ from billed cost.
- [OpenCost Specification](https://opencost.io/docs/specification/). Explains provisioned and usage-based costs and the split between workload and idle costs in a shared cluster.

Verified on: 2026-12-28
