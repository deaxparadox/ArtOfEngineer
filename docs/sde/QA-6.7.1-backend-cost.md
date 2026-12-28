<a id="topic-6-7-1"></a>
# 6.7.1 Backend cost: compute, DB, egress, log/metric volume

Guide's model usage stays flat after a release, but its backend bill rises by $360. The team starts discussing a cheaper model. First check what changed in the bill. Guide may be paying to move the same policy text twice or to ingest a copy of every retrieval result.

## 6.7.1.1 Tie the charges to the work

A **billing meter** records a quantity that a service prices, such as instance time, provisioned storage, or bytes transferred. Start by grouping invoice lines by service, resource, region, and usage type for the affected window. Connect them to application measurements that explain the quantity. A bill tells you what was charged. A request trace and a deployment timeline help explain why.

For this hypothetical Guide review, take two equal windows with one million eligible questions each. Total model charges are outside this table and are stable. The dollars are illustrative. **Egress** means data leaving a specified network or service boundary.

| Backend line | Earlier | Current | Work to inspect |
| --- | ---: | ---: | --- |
| Compute | $480 | $480 | API and worker instance time and task sizes |
| Database (DB) | $410 | $450 | Provisioned capacity, storage, backups, and billed read/write work |
| Network | $190 | $300 | Transfers across regions or other billed boundaries |
| Logs and metrics | $120 | $330 | Log bytes ingested and retained, and billed metric series or samples |
| Total | $1,200 | $1,560 | $360 increase at the same question volume |

The largest change is $210 in telemetry. Suppose the invoice and exporter counts show 300 additional billed gigabytes of log ingestion at an assumed $0.50 per gigabyte, plus $60 in custom metrics. The ingestion increase accounts for $150. The metrics increase still needs its own explanation. Check whether a deployment added a request ID as a label so every new value creates a series, as in [6.5.4](QA-6.5.4-cardinality-cost.md#topic-6-5-4). Shortening retention affects storage of retained data. It does not recover the charge for bytes already ingested.

## 6.7.1.2 Follow the expensive request across boundaries

At the same eligible volume, Guide's new diagnostics copy full retrieval results to a log collector. The query engine also fetches large excerpts from a database in another region. Group bytes by origin, destination, and route before attributing the $110 network difference. The same application payload can traverse a database connection, a region boundary, and a telemetry pipeline. Billing rules vary by direction, placement, and service, so confirm those paths against the provider's usage types. Placing a read path nearer its data can reduce transfer and latency, but replicate only where the workload and failure plan justify the extra copy.

For the database line, pair query counts with rows read or sent, execution time, and input/output activity. Retries and queries that select unused columns may increase work at the same question volume. A managed database can charge separately for its instance, storage, backups, and certain input/output configurations. Dropping unnecessary reads can lower load well before it yields an invoice saving. A fixed provisioned tier has to be resized or retired before its baseline charge changes.

Useful operational evidence can survive cheaper collection. Keep Guide's terminal counters and necessary security records. For diagnostic logs, retain controlled fields such as trace ID, outcome, elapsed time, and passage identifiers. Sample verbose diagnostic events where the incident can still be inspected. Compare billed ingestion, the new-series rate, and whether responders can still correlate the requests they need.

## 6.7.1.3 Try it when memory use falls and price stays flat

The team removes an expensive transformation. The API now uses half as much CPU, but the compute line is unchanged. Has the work saved anything? What would make a price reduction observable?

**Worked answer.** Guide now has more CPU headroom on the same instances. The billed instance time can stay the same. Verify CPU, memory, queue wait, latency, and failover headroom on a smaller fleet or smaller instance class under comparable load. Once eligible capacity is retired or resized, compare the billed hours and rates. [6.7.2](QA-6.7.2-rightsizing-and-caching.md#topic-6-7-2) develops that test and considers what happens when a cache takes work off the primary path.

## Sources

- [Amazon EC2 On-Demand Instance Pricing](https://aws.amazon.com/ec2/pricing/on-demand/) documents billable instance time and transfer charges.
- [Amazon RDS for PostgreSQL Pricing](https://aws.amazon.com/rds/postgresql/pricing/) distinguishes instance, storage, backup, and input/output charges by configuration.
- [Amazon CloudWatch Pricing](https://aws.amazon.com/cloudwatch/pricing/) provides separate billing examples for log ingestion, retention, and custom metrics.
- [Microsoft Learn, Unit Economics](https://learn.microsoft.com/en-us/cloud-computing/finops/framework/quantify/unit-economics) explains connecting technology usage and cost to units of product work.

Verified on: 2026-12-28
