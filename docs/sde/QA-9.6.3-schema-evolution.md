<a id="topic-9-6-3"></a>
# 9.6.3 Schema evolution

Acme adds a service tier to its dispatch records. The report worker is upgraded today, but it can be asked to replay last week's archive. During rollout, yesterday's worker may also receive new records. Before deploying, the team has to test each reader against the files it may actually see.

## 9.6.3.1 Name the writer and reader before calling a change compatible

**Schema evolution** is changing a data contract while data or software using earlier versions still exists. The **writer schema** describes the fields and types used to encode a record. The **reader schema** describes the structure the receiving program expects. In the Avro example in [9.3.3 CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3), the container file supplied the writer schema, and the caller passed the reader schema explicitly.

The lab uses the direction names commonly used by schema registries. A **schema registry** records versions for a stream or contract and can check new versions against previously registered ones.

| Direction | Reader | Writer | Why Acme needs it |
| --- | --- | --- | --- |
| Backward | New | Old | Upgraded workers replay files they already retain |
| Forward | Old | New | Older workers remain active as producers roll forward |
| Full | Both directions | Both directions | The deployment can mix versions in either order |

Acme wants an Avro field `service_tier` with a documented default of `"standard"` for records written before tiers existed. The reader can fill this field when the old writer has no such field. The old reader ignores the additional field on messages from a new writer. Because the choice is explicit and tested in both directions, this addition is compatible in the tested pair. If historical service tier is unknown, a nullable field and null default would better express what the data actually says.

```python
ADDED = schema(EVENT_ID, SITE, WAIT, {**TIER, "default": "standard"})
REQUIRED = schema(EVENT_ID, SITE, WAIT, TIER)
```

Each call builds an Avro record definition using the shared fields. The dictionary expansion adds a default to the definition passed to `ADDED` while leaving the original field definition available for `REQUIRED`. A new reader using `REQUIRED` rejects the old file. It cannot recover a missing field that it has been told to expect without a default.

## 9.6.3.2 Test the full replay horizon

Now Acme renames `site` to `dispatch_site`. The new reader can give its field the alias `site`, an alternate writer-side name to resolve during decoding. It reads the old row for `e1` and yields `dispatch_site="A"`. The old reader still asks for the field `site`, so it rejects a file written with only `dispatch_site`.

A second rename changes `dispatch_site` to `facility` and gives the latest reader just the alias `dispatch_site`. The latest reader can decode a file from the middle version. It cannot decode an original file whose field is named `site`. Both adjacent backward checks passed, yet a rebuild directly from the oldest version fails.

**Transitive compatibility** means checking the configured direction against the full set of prior versions under the policy. For Acme, the necessary reach is at least as far back as the retained inputs it may replay. Adding both old aliases to the new reader can address this specific chain, provided the original names were unambiguous and the writer fields still mean the same thing. If older readers are still deployed, an explicit period of writing the old and new names can support a staged migration. Readers can compare the values during that period, and the old name can be removed only when the supported consumer and replay policy allows it.

## 9.6.3.3 Verify meaning as well as field resolution

Suppose a firmware change writes wait in seconds into the integer field `wait_minutes`. The test simulates that change for `e1` by substituting 120 for the former 2. The Avro reader accepts the integer. The dashboard would interpret it as 120 minutes. This is a semantic change even though the types still match. An explicitly named seconds field, a documented conversion, and examples with known waits allow the receiving system to check that the units stayed consistent.

Run [check_dispatch_schema_versions.py](code/9.6.3/check_dispatch_schema_versions.py) with `python code/9.6.3/check_dispatch_schema_versions.py` using the [9.6 setup](code/README.md#run-9-6). It was tested with Python 3.13.11 and fastavro 1.15.0. The code writes actual Avro containers in memory and checks both successful reads and schema-resolution failures. An equivalent change in a warehouse or table format needs its own engine-specific check. The experiment establishes what these Avro readers can decode. Verify the table engine and deployment protocol separately.

## 9.6.3.4 Try it yourself

Acme adds the alias `site` alongside `dispatch_site` to the latest reader's `facility` field. Will that let the latest reader replay original files? Will it also let the original reader decode new files that contain only `facility`?

<details>
<summary>Worked answer</summary>

The latest reader can resolve `facility` from either historical name and can replay the original file if the other fields still match. The original reader is unchanged. It still expects `site` and has no default or appropriate alias for `facility`. It therefore cannot read the new-only layout. Run the second direction separately and use an overlap period or upgrade the old consumers if that direction is required.

</details>

Readable rows can still be incomplete or semantically wrong. The next lesson checks what a dataset must establish before Acme publishes it. [9.6.4 Data-quality checks](QA-9.6.4-data-quality-checks.md#topic-9-6-4)

## 9.6.3.5 Complete runnable example

```python file=check_dispatch_schema_versions.py
from io import BytesIO

from fastavro import reader, writer
from fastavro.read import SchemaResolutionError


def schema(*fields):
    return {"name": "Dispatch", "type": "record", "fields": list(fields)}


EVENT_ID = {"name": "event_id", "type": "string"}
SITE = {"name": "site", "type": "string"}
WAIT = {"name": "wait_minutes", "type": ["null", "int"]}
TIER = {"name": "service_tier", "type": "string"}
V1 = schema(EVENT_ID, SITE, WAIT)
ADDED = schema(EVENT_ID, SITE, WAIT, {**TIER, "default": "standard"})
REQUIRED = schema(EVENT_ID, SITE, WAIT, TIER)
RENAMED = schema(EVENT_ID, {**SITE, "name": "dispatch_site", "aliases": ["site"]}, WAIT)
RENAMED_AGAIN = schema(
    EVENT_ID, {**SITE, "name": "facility", "aliases": ["dispatch_site"]}, WAIT
)

OLD_ROWS = [
    {"event_id": "e1", "site": "A", "wait_minutes": 2},
    {"event_id": "e8", "site": "B", "wait_minutes": None},
]


def transcode(written_as, read_as, rows):
    buffer = BytesIO()
    writer(buffer, written_as, rows)
    buffer.seek(0)
    return list(reader(buffer, reader_schema=read_as))


def expect_rejection(written_as, read_as, rows):
    try:
        transcode(written_as, read_as, rows)
    except SchemaResolutionError:
        return
    raise AssertionError("Expected incompatible writer and reader schemas")


def main():
    with_tier = [{**row, "service_tier": "standard"} for row in OLD_ROWS]
    assert transcode(V1, ADDED, OLD_ROWS) == with_tier
    assert transcode(ADDED, V1, with_tier) == OLD_ROWS
    expect_rejection(V1, REQUIRED, OLD_ROWS)
    print("Addition with a default passed in both directions; required field failed old data.")

    renamed_rows = transcode(V1, RENAMED, OLD_ROWS)
    assert renamed_rows[0]["dispatch_site"] == "A"
    expect_rejection(RENAMED, V1, renamed_rows)
    assert transcode(RENAMED, RENAMED_AGAIN, renamed_rows)[0]["facility"] == "A"
    expect_rejection(V1, RENAMED_AGAIN, OLD_ROWS)
    print("The latest reader accepted the prior rename but rejected the original archive.")

    changed_units = [{**OLD_ROWS[0], "wait_minutes": 120}]
    decoded = transcode(V1, ADDED, changed_units)
    assert decoded[0]["wait_minutes"] == 120
    print("Schema resolution accepted 120; it cannot detect a minutes-to-seconds change.")


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Avro 1.12.0 Specification, Schema Resolution](https://avro.apache.org/docs/1.12.0/specification/#schema-resolution). Documents field matching, reader defaults, and missing-field errors.
- [Apache Avro 1.12.0 Specification, Aliases](https://avro.apache.org/docs/1.12.0/specification/#aliases). Describes using reader aliases to resolve names in a writer schema.
- [Confluent Schema Registry, Schema Evolution and Compatibility](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html). Defines the direction and version coverage of registry compatibility modes.

Verified on: 2026-12-30
