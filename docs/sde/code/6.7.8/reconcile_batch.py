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
