<a id="topic-9-3-3"></a>
# 9.3.3 CSV and JSON vs Parquet and Avro

Acme keeps its four validated dispatches in an export that operations can open in a spreadsheet. That export is easy to send to another team. A dashboard that queries Site B over a month has a different request. It wants two fields, event ID and wait, from one site. Meanwhile, a service that replays historical dispatches needs to read old events after its message contract adds a priority flag. The spreadsheet needs portability, the dashboard needs selective reads, and the replay service needs compatible records.

## 9.3.3.1 Notice what the text file can tell you

**CSV**, or comma-separated values, represents records as fields inside a text file. A header can name the fields, and quoting allows commas or line breaks inside a field. The values are text at the parsing boundary. Acme has to supply the type and missing-value conventions. The following shows two records from the same input used in [9.3.2 Generators](QA-9.3.2-generators.md#topic-9-3-2).

```csv
event_id,site,occurred_minute,wait_minutes
e1,A,2,2
e8,B,9,
```

Python's `csv.DictReader` returns `"2"` in the wait field for `e1` and the empty string for `e8`. The consumer needs an agreement that an empty wait means missing, as well as a policy for codes with leading zeros, timestamp zones, and invalid numbers. A quoted comma in a field stays inside that field when the reader uses the matching dialect. Splitting each line on commas cannot apply that quoting rule.

**JSON**, or JavaScript Object Notation, represents objects, arrays, strings, numbers, Boolean values, and `null` as text. The same two events can preserve the distinction between a number and a missing measurement directly.

```json
[
  {"event_id": "e1", "site": "A", "occurred_minute": 2, "wait_minutes": 2},
  {"event_id": "e8", "site": "B", "occurred_minute": 9, "wait_minutes": null}
]
```

Python's decoder returns integer 2 and `None`. A field with `null` is present, while an omitted field has no key. JSON syntax supports both. Acme needs a separate contract to decide which forms are acceptable. A JSON array is convenient for a small export. The standard-library `json.load` constructs the decoded document, so a large array still needs memory for every record. A producer and consumer can instead agree on one JSON value per line and parse complete lines individually, or use a streaming parser that understands arrays.

## 9.3.3.2 Read a few columns from a large table

For the dashboard, Acme writes the validated data to **Parquet**, a binary column-oriented file format introduced in [9.1.5 Lake, warehouse, and lakehouse](QA-9.1.5-lake-warehouse-and-lakehouse.md#topic-9-1-5). In a **row group**, the file stores a collection of rows, with a separate **column chunk** holding each column's values for those rows. Readers consult file metadata to locate the chunks they need. Reading only selected output columns is called **projection**. Filters can use additional columns even if those columns do not appear in the result.

Acme orders the four fixture rows by site and supplies a schema to PyArrow. `PARQUET_SCHEMA` declares which fields are text or integers and which may hold missing values. When `write_table` takes two successive rows at a time, each resulting row group covers a single site.

```python
table = pa.Table.from_pylist(EVENTS, schema=PARQUET_SCHEMA)
pq.write_table(table, path, row_group_size=2, compression="snappy")
```

Snappy is the **codec** used here to compress and decompress the stored data. PyArrow numbers the row groups starting at zero.

```text
Group 0: events e1 and e3 | site A, A | wait 2, 6
Group 1: events e2 and e8 | site B, B | wait 12, null
```

If the file stores minimum and maximum site values for each row group, a reader can rule out group 0 when the query asks for Site B. This is **row-group pruning**. Group 1 remains eligible because its bounds include B. Bounds can prove that a group has no matches. An eligible group may still contain rows that the filter will discard.

The following excerpt assumes `path` points to the file written by the full example. `ds` is `pyarrow.dataset`. `ds.field` builds an expression that refers to a column. Comparing it to `"B"` constructs a filter for the dataset reader.

```python
predicate = ds.field("site") == "B"
dataset = ds.dataset(path, format="parquet")
projected = dataset.to_table(
    columns=["event_id", "wait_minutes"],
    filter=predicate,
)
```

The file has a schema with a nullable integer wait, so `e8` still has a missing wait and `e2` still has 12. The test uses PyArrow's `split_by_row_group` to see which row groups remain eligible and observes only group 1. It also checks that the returned rows contain just the two requested columns. In a real archive, clustering records by a common filter can help the statistics rule out more groups. If every group mixes A and B, both groups in this fixture remain possible matches. Small files, the chosen codec, and the engine's access pattern also affect speed. This experiment records planning eligibility and results for one file. Measuring read latency or bytes fetched requires observing the reader during the scan.

## 9.3.3.3 Decode complete records across a schema change

**Avro** is a schema-based serialization system that encodes binary records in field order. A **schema** specifies the fields and types that the software uses to encode and decode the record. An Avro **object container file** stores the writer's schema in its header and stores batches of encoded records in blocks. Other transports can identify the writer schema in another way. Acme's replay service usually consumes complete dispatches, so this example follows the record layout.

The original Avro schema gives `wait_minutes` the type `["null", "int"]`. This is a **union**, a field declaration with multiple permitted types. It preserves the typed distinction between 12 and a missing wait. The full example calls `writer(sink, AVRO_SCHEMA, EVENTS)` from fastavro to store those records and the writer schema together. The service now wants to use a reader schema with a Boolean `priority` field. Acme has explicitly decided that old dispatches should be treated as ordinary priority. The following excerpt supplies that interpretation while decoding the old file.

```python
priority = {"name": "priority", "type": "boolean", "default": False}
new_schema = {
    **AVRO_SCHEMA,
    "fields": [*AVRO_SCHEMA["fields"], priority],
}
with path.open("rb") as source:
    evolved = list(reader(source, reader_schema=new_schema))
```

The dictionary expansion copies the writer schema's record name and other settings and then replaces its field list with an extended one. `reader` is from `fastavro`. It reads the original schema from the file and resolves it against `new_schema`. The old writer omitted the field from its schema, so the reader inserts its declared default for each of the four events. The file is unchanged. Removing that default makes this particular reader incompatible with the old writer, and the lab observes a schema resolution error. If old priority is genuinely unknown, Acme could instead model it as nullable with a null default. Defaults encode a business decision about missing information.

## 9.3.3.4 Choose by the work the reader does

| Format | Useful Acme case | What the consumer has to manage |
| --- | --- | --- |
| CSV | Inspect or import a flat extract | Delimiter and quoting rules, text-to-type conversion, missing fields |
| JSON | Exchange readable events with structured fields | Required keys, numeric interpretation, and framing for large streams |
| Parquet | Scan a few columns across many curated dispatches | Supported schemas and codecs, file and row-group layout, table metadata if several files form a table |
| Avro | Replay typed event records across producer versions | Access to the writer schema and tested reader compatibility |

Run [compare_dispatch_formats.py](code/9.3.3/compare_dispatch_formats.py) with `python code/9.3.3/compare_dispatch_formats.py`. The script writes all four files to a temporary directory and checks them with Python 3.13.11, PyArrow 27.0.0, and fastavro 1.15.0. It tests round trips, a filtered Parquet projection, and both compatible and incompatible Avro reads. The four-record fixture is sized to make each decoded value and row group easy to inspect. Compression ratios and timings on production data depend on the actual records, file sizes, and reader workloads.

## 9.3.3.5 Try it yourself

Rewrite Acme's Parquet fixture in original scan order, so the two row groups contain `(e1, e2)` and `(e3, e8)`. What changes for a Site B filter? What remains true about the requested columns and the result?

<details>
<summary>Worked answer</summary>

Each group now spans sites A and B, and neither group's site bounds can rule out B. Both groups remain eligible. Projection still limits the output to event ID and wait, and filtering still returns only `e2` and `e8`, with waits 12 and missing. The filter is just as selective in the final result, while the layout gives the reader less opportunity to skip work.

</details>

Successful decoding tells Acme how to interpret fields. It takes another check to tell whether the decoded records meet the pipeline's rules. [9.3.4 Validation with Pydantic and pandera](QA-9.3.4-validation-with-pydantic-and-pandera-concept.md#topic-9-3-4)

## 9.3.3.6 Complete runnable example

```python file=compare_dispatch_formats.py
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastavro import reader, writer
from fastavro.read import SchemaResolutionError
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

EVENTS = [
    {"event_id": "e1", "site": "A", "occurred_minute": 2, "wait_minutes": 2},
    {"event_id": "e3", "site": "A", "occurred_minute": 7, "wait_minutes": 6},
    {"event_id": "e2", "site": "B", "occurred_minute": 4, "wait_minutes": 12},
    {"event_id": "e8", "site": "B", "occurred_minute": 9, "wait_minutes": None},
]

PARQUET_SCHEMA = pa.schema([
    pa.field("event_id", pa.string(), nullable=False),
    pa.field("site", pa.string(), nullable=False),
    pa.field("occurred_minute", pa.int32(), nullable=False),
    pa.field("wait_minutes", pa.int32()),
])

AVRO_SCHEMA = {
    "type": "record",
    "name": "Dispatch",
    "fields": [
        {"name": "event_id", "type": "string"},
        {"name": "site", "type": "string"},
        {"name": "occurred_minute", "type": "int"},
        {"name": "wait_minutes", "type": ["null", "int"]},
    ],
}


def check_text_files(directory):
    csv_path = directory / "dispatch.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as sink:
        output = csv.DictWriter(sink, fieldnames=list(EVENTS[0]))
        output.writeheader()
        output.writerows(EVENTS)
    with csv_path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    expected_csv = [
        {key: "" if value is None else str(value) for key, value in event.items()}
        for event in EVENTS
    ]
    assert rows == expected_csv

    json_path = directory / "dispatch.json"
    json_path.write_text(json.dumps(EVENTS, allow_nan=False), encoding="utf-8")
    decoded = json.loads(json_path.read_text(encoding="utf-8"))
    assert decoded == EVENTS
    print("CSV wait fields:", repr(rows[0]["wait_minutes"]), repr(rows[-1]["wait_minutes"]))
    print("JSON wait fields:", decoded[0]["wait_minutes"], decoded[-1]["wait_minutes"])


def check_parquet(path):
    table = pa.Table.from_pylist(EVENTS, schema=PARQUET_SCHEMA)
    pq.write_table(table, path, row_group_size=2, compression="snappy")
    stored = pq.ParquetFile(path)
    assert stored.num_row_groups == 2
    assert stored.read().to_pylist() == EVENTS

    predicate = ds.field("site") == "B"
    dataset = ds.dataset(path, format="parquet")
    (fragment,) = dataset.get_fragments()
    groups = fragment.split_by_row_group(predicate)
    selected_groups = [group.row_groups[0].id for group in groups]
    assert selected_groups == [1]
    projected = dataset.to_table(columns=["event_id", "wait_minutes"], filter=predicate)
    assert projected.to_pylist() == [
        {"event_id": "e2", "wait_minutes": 12},
        {"event_id": "e8", "wait_minutes": None},
    ]
    print("Parquet row groups eligible:", selected_groups, "| rows:", projected.to_pylist())


def check_avro(path):
    with path.open("wb") as sink:
        writer(sink, AVRO_SCHEMA, EVENTS)

    with path.open("rb") as source:
        assert list(reader(source)) == EVENTS

    priority = {"name": "priority", "type": "boolean"}
    new_schema = {
        **AVRO_SCHEMA,
        "fields": [*AVRO_SCHEMA["fields"], {**priority, "default": False}],
    }
    with path.open("rb") as source:
        evolved = list(reader(source, reader_schema=new_schema))
    assert evolved == [{**event, "priority": False} for event in EVENTS]
    print("Avro older records read with priority:", [row["priority"] for row in evolved])

    missing_default = {**AVRO_SCHEMA, "fields": [*AVRO_SCHEMA["fields"], priority]}
    with path.open("rb") as source:
        try:
            list(reader(source, reader_schema=missing_default))
        except SchemaResolutionError:
            print("Avro reader adding priority without a default failed.")
        else:
            raise AssertionError("Expected incompatible reader schema to fail")


def main():
    with TemporaryDirectory() as directory:
        path = Path(directory)
        check_text_files(path)
        check_parquet(path / "dispatch.parquet")
        check_avro(path / "dispatch.avro")


if __name__ == "__main__":
    main()
```

## Sources

- [RFC 4180, Common Format and MIME Type for CSV Files](https://datatracker.ietf.org/doc/html/rfc4180#section-2). Describes headers, delimiters, and quoted fields. October 2005.
- [RFC 8259, The JSON Data Interchange Format](https://datatracker.ietf.org/doc/html/rfc8259#section-3). Defines JSON's value types, including numbers and null. December 2017.
- [Apache Parquet File Format](https://parquet.apache.org/docs/file-format/). Describes row groups, column chunks, and how readers locate selected columns.
- [Apache Arrow 27.0.0, ParquetFileFragment](https://arrow.apache.org/docs/python/generated/pyarrow.dataset.ParquetFileFragment.html#pyarrow.dataset.ParquetFileFragment.split_by_row_group). Documents the row-group filtering inspection used in the example.
- [Apache Avro 1.12.0 Specification](https://avro.apache.org/docs/1.12.0/specification/#schema-resolution). Defines reader and writer schema resolution, including when an added field needs a default.

Verified on: 2026-12-30
