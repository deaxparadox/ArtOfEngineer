<a id="topic-9-1-1"></a>
# 9.1.1 Data lifecycle

At 09:10 the dispatch dashboard says Site A sent one parcel. After a recount at 09:15 it says two for the same ten minutes. Both reports came from the same pipeline. Which one should a shift lead trust? Acme, a fictional parcel operator, needs a way to explain the change and reconstruct exactly what either report knew when it was published.

## 9.1.1.1 Follow one scan into the dashboard

When parcel P17 leaves Site A, a scanner records a dispatch at 09:02. This is an **event**, a record of something that happened, with a stable ID, `e1`. The app also keeps a current status for each parcel. The status can later become `delivered`, but the dispatch event is still evidence of what happened at 09:02. Counting rows whose current status is `dispatched` would give a different answer once the first delivery completes.

The **data lifecycle** covers what happens to the record from capture to retirement. **Ingestion** brings data into a system that can process it. Acme's pipeline receives `e1` at 09:03 and keeps the scan time and arrival time separately. When the scanner retries at 09:08, Acme can retain both receipts while counting the dispatch once. That depends on the scanner preserving the event ID across retries. Grouping by parcel ID instead would also collapse two legitimate dispatches if a returned parcel was shipped again.

| Event | Parcel | Site | Scan time, UTC | Arrival time, UTC |
| --- | --- | --- | --- | --- |
| `e1` | P17 | A | 09:02 | 09:03 |
| `e2` | P18 | B | 09:04 | 09:06 |
| `e1` retry | P17 | A | 09:02 | 09:08 |
| `e3` | P19 | A | 09:07 | 09:12 |

The raw input describes deliveries of records to the pipeline. A **transformation** turns those records into a usable data set. Acme checks that each site code is known and keeps one row per dispatch event. A summarization step groups those rows by site and by the time of the scan. **Serving** makes the result available to consumers, in this case the shift dashboard.

```text
Scanner -> Arrival records -> Validated dispatch events
                                        |
                                        v
                               Counts by site and time
                                        |
                                        v
                                    Dashboard
```

When the 09:10 report is published, it can include `e1` and `e2`. The pipeline has yet to receive `e3`. A recount at 09:15 includes it in the original interval because the scan occurred at 09:07. Both answers can be accurate for their respective input cutoffs. A caption such as “09:00 through 09:09 UTC, data received before 09:10 UTC” lets the reader tell the difference. The second report can explicitly supersede the first.

## 9.1.1.2 Work backward from the answer

Suppose a Site A manager asks which parcel raised the count from one to two. A stored number alone cannot answer. Acme needs **lineage**, the record of which inputs and processing steps produced an output. A useful publication record for this example includes the output's site and interval, the exact input snapshot or log positions, and the version of the code and site-code mapping that processed them. A snapshot identifies a fixed view of data. A timestamp printed on the dashboard explains freshness, while a recorded input boundary lets an engineer recover the actual inputs. Those two facts can differ if a transaction commits after a reader starts its snapshot.

Lineage helps separate several explanations for a changed number. If the input boundary advances and the rules stay fixed, look for a new arrival such as `e3`. If the inputs stay fixed and the mapping changes, look for a scan that moved between sites. Running part of a pipeline again is called **reprocessing**. Reproducing an old publication requires the old inputs and rules. Reprocessing with today's rules can deliberately produce a corrected answer from those same inputs.

## 9.1.1.3 Decide what survives the report

Acme's illustrative retention policy keeps approved scan records for 30 days and daily site totals for 12 months. It needs the event detail to resolve most shift disputes, and a year of counts to compare seasonal demand. After day 30 it can still read a saved count. Recovering the parcel IDs behind that count requires detail that may have been deleted. Keep only the fields each purpose needs. A dashboard needs site and time, so the recipient's contact details can stay in the operational system.

**Archiving** moves infrequently accessed data into storage suited to occasional retrieval. It can save money at the cost of longer recovery. **Expiration** implements a retention decision by removing eligible data. Trace each copy before treating expiration as complete. For example, in a versioning-enabled Amazon Simple Storage Service (S3) bucket, an expiration action on the current object can create a delete marker while an older object version remains retrievable. Acme would have to account for those versions, backups, and any extracts. Backup restores also need a procedure that reapplies any corrections or deletions that happened after the backup.

For a scheduled rebuild, the earliest recoverable day depends on the shortest retention period among its essential inputs. A year of scan data is insufficient if only a month of historical site mappings survives and site codes can change.

## 9.1.1.4 Try it yourself

A supervisor opens a screenshot of the 09:10 report a month later. The dashboard now shows two for Site A in that interval. Which evidence lets you verify the screenshot's count, and what can you still establish after the raw scans expire?

<details>
<summary>Worked answer</summary>

Recover the 09:10 input boundary and the versions of the validation and grouping rules. The selected inputs contain two deliveries with ID `e1`, both representing the same Site A dispatch. The saved count should therefore be one. The later input boundary includes `e3`. If the underlying event detail has expired, retained publications and their lineage can show which answer was served under which input boundary and rules. They cannot by themselves reconstruct the parcel IDs or independently recompute the count.

</details>

A dispatch record can outlive the parcel state it once changed. The scanner's need for a current state and the supervisor's need for a history lead to two kinds of workload. [9.1.2 OLTP vs OLAP](QA-9.1.2-oltp-vs-olap.md#topic-9-1-2)

## Sources

- [W3C An Overview of the PROV Family of Documents](https://www.w3.org/TR/prov-overview/). Defines provenance in terms of the entities, activities, and people involved in producing data. Working Group Note, April 2013.
- [Amazon S3 Lifecycle configuration elements](https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html#intro-lifecycle-rules-actions). Documents transitions and the distinct expiration actions for current and noncurrent versions.
- [Amazon S3 Expiring objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-expire-general-considerations.html). Explains what an expiration action does in a versioning-enabled bucket.

Verified on: 2026-12-29
