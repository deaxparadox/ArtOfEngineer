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
