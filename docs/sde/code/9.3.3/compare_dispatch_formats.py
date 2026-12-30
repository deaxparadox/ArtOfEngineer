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
