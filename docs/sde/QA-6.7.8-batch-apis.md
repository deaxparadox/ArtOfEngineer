<a id="topic-6-7-8"></a>
# 6.7.8 Batch APIs

Acme schedules a new policy handbook for publication next week. Guide has ten thousand excerpt summaries to prepare for review. Those background jobs do not need a response in eight seconds. The live question stream does. Putting both on the same interactive path is expensive and gives the background work a chance to crowd out user questions.

## 6.7.8.1 Select the workload that can wait

A **batch API** accepts a group of inputs for asynchronous processing. Guide submits the work, tracks its state, and imports results later. OpenAI's Batch API currently documents lower token prices, a 24-hour completion window, and separate queued capacity from the standard per-minute rate limits. A queued request can still expire. Budget time for submission, output download, validation, and recovery. A job due at noon tomorrow cannot assume that starting at noon today leaves time for any of those steps.

In a hypothetical plan, ten thousand synchronous jobs at $0.004 each would cost $40. At $0.002 each in batch, the same model workload would cost $20 if every job completed there. If 500 are confirmed unprocessed and have to run synchronously, the total is `9,500 × $0.002 + 500 × $0.004 = $21` before review, storage, and coordination costs. Price any already consumed usage if an attempted result must be regenerated. Guide keeps live policy answers on the interactive path and budgets this discount for work that can wait.

## 6.7.8.2 Keep the identity stable when the order changes

Guide builds a **manifest**, a retained list of the work submitted, including source and revision identity, expected output type, and a stable request identifier. OpenAI accepts a file of **JSON Lines**, one JSON object per line. Each line has a unique `custom_id` within the input file. Save the provider batch ID and the manifest together. If submissions or downloads are repeated, scope the local import by batch as well as by item. A `custom_id` allows you to match outputs to inputs. It cannot prevent a separately submitted batch from consuming resources again.

Suppose the weekend summary finishes before the contractor-duration summary. The application can attach each result using its ID. With row-position mapping, Guide might file the weekend text under the badge rule. After the batch reaches a terminal state, download both the output and error artifacts. Confirm which requests completed, expired, returned a permanent error, or remain unaccounted for. A successful HTTP response also needs a valid completed content result before Guide can accept it.

Only resubmit work known to need another attempt. A confirmed `batch_expired` item can return to the queue within the remaining deadline. An invalid input needs correction. An ID missing from the artifacts needs investigation first. Check that both files were retrieved in full and the manifest belongs to that batch. Before applying a valid result, check that its source revision still matches the publication job. Use a stable local write identity and an atomic update so replaying the import cannot apply the result twice.

## 6.7.8.3 Reconcile a partial result set

This local example starts after a provider-specific adapter has interpreted the wire format. Its compact JSON Lines records have `custom_id` and a local `state`: `ready` for a validated output, `retryable` for a confirmed retry candidate, or `rejected` for an input needing attention. A ready record contains a short example summary. The fixture holds an intentionally absent ID, `p42-labels`. The code uses set difference for the unresolved items.

```python
for key, row in seen.items():
    groups[row["state"]].add(key)
groups["unresolved"] = manifest - seen.keys()
```

The weekend summary lands in `ready` regardless of which line arrived first. Reimporting the same download adds no new IDs to that group. A contradictory result for the same ID fails reconciliation. After grouping, the application can choose which confirmed failures are worth retrying under its deadline and cost budget. This example has no provider calls, persistent storage, or output publication.

Run `python code/6.7.8/reconcile_batch.py` from `docs/sde` with Python 3.13 and the standard library. The result is two validated fixture outputs, one retry candidate, one rejection, and one unresolved ID. Keep real uploads and downloads within approved data handling. OpenAI's current data controls list `/v1/batches` and `/v1/files` as ineligible for Zero Data Retention. Check the actual endpoint policy before submitting internal documents.

Runnable file [reconcile_batch.py](code/6.7.8/reconcile_batch.py).

```python file=reconcile_batch.py
"""Join synthetic, normalized Batch JSONL to a Guide submission manifest."""
import json


def reconcile(manifest, *downloads):
    accepted_states = {"ready", "retryable", "rejected"}
    seen = {}
    for download in downloads:
        for line in download.splitlines():
            row = json.loads(line)
            key = row["custom_id"]
            if key not in manifest:
                raise ValueError(f"unexpected result ID: {key}")
            if row["state"] not in accepted_states:
                raise ValueError(f"unclassified result: {key}")
            if key in seen and seen[key] != row:
                raise ValueError(f"conflicting results: {key}")
            seen[key] = row

    groups = {state: set() for state in accepted_states}
    for key, row in seen.items():
        groups[row["state"]].add(key)
    groups["unresolved"] = manifest - seen.keys()
    return groups


def main():
    manifest = {"c42-summary", "w9-summary", "e42-summary", "p42-summary", "p42-labels"}
    output = """{"custom_id":"w9-summary","state":"ready","summary":"Weekend approver"}
{"custom_id":"c42-summary","state":"ready","summary":"Contractor duration"}"""
    errors = """{"custom_id":"e42-summary","state":"retryable","reason":"batch_expired"}
{"custom_id":"p42-summary","state":"rejected","reason":"invalid request body"}"""

    report = reconcile(manifest, output, errors, output)
    assert report == {
        "ready": {"w9-summary", "c42-summary"},
        "retryable": {"e42-summary"},
        "rejected": {"p42-summary"},
        "unresolved": {"p42-labels"},
    }
    assert reconcile(manifest, errors, output) == report

    conflict = '{"custom_id":"w9-summary","state":"rejected","reason":"duplicate conflict"}'
    unknown_id = '{"custom_id":"other-job","state":"ready","summary":"other batch"}'
    for row in (conflict, unknown_id):
        try:
            reconcile(manifest, output, errors, row)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted inconsistent batch data")
    print("2 results ready, 1 eligible for retry, 1 rejected, 1 still unresolved.")


if __name__ == "__main__":
    main()
```

## 6.7.8.4 Try it when the source moves before the result arrives

The batch returns a valid summary for `W9`, but the current publication now needs `W10`. There is an hour left before review starts. Should the importer mark the current item complete?

**Worked answer.** Record the completed work against its original revision and keep it out of the current publication. Submit only the needed revision through a path with time to validate it. If there is no safe path in the deadline, leave the summary unavailable or defer publication according to the product contract. Track the cost of the earlier completed work too. [6.7.9](QA-6.7.9-agent-step-and-token-caps.md#topic-6-7-9) looks at limiting repeated calls while a user is still waiting.

## Sources

- [OpenAI Batch API](https://developers.openai.com/api/docs/guides/batch) documents submission, pricing and limits, `custom_id` reconciliation, error files, and expiration.
- [OpenAI API Pricing](https://developers.openai.com/api/docs/pricing) distinguishes Batch rates and supported models from other service tiers.
- [OpenAI Data Controls](https://developers.openai.com/api/docs/guides/your-data) lists endpoint-specific retention and eligibility for Zero Data Retention.

Verified on: 2026-12-28
