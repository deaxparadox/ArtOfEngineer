"""Check Guide's read-only tool boundary with local fixtures."""

import json


def parse_lookup(arguments: str) -> tuple[str, int]:
    payload = json.loads(arguments)
    if not isinstance(payload, dict) or payload.keys() != {"source_id", "revision"}:
        raise ValueError("expected source_id and revision")
    source_id = payload["source_id"]
    revision = payload["revision"]
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be a non-empty string")
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    return source_id, revision


def read_index_status(
    arguments: str,
    tenant: str,
    allowed: set[tuple[str, str, int]],
    index_status: dict[tuple[str, str, int], str],
) -> str:
    source_id, revision = parse_lookup(arguments)
    key = (tenant, source_id, revision)
    if key not in allowed:
        return "unavailable"
    return index_status.get(key, "unavailable")


def main() -> None:
    index_status = {("acme", "manual", 42): "indexed", ("beta", "manual", 42): "pending"}
    allowed = {("acme", "manual", 42)}
    current = '{"source_id":"manual","revision":42}'
    assert read_index_status(current, "acme", allowed, index_status) == "indexed"
    assert read_index_status(current, "beta", allowed, index_status) == "unavailable"
    assert read_index_status(
        '{"source_id":"manual","revision":43}', "acme", allowed, index_status
    ) == "unavailable"

    for arguments, expected in (
        ('{"document_id":"manual","revision":42}', "expected source_id and revision"),
        ('{"source_id":"manual","revision":true}', "revision must be a positive integer"),
        ('{"source_id":"","revision":42}', "source_id must be a non-empty string"),
    ):
        try:
            parse_lookup(arguments)
        except ValueError as exc:
            assert str(exc) == expected
        else:
            raise AssertionError(f"expected argument rejection for {arguments}")

    print("Current schema accepted. Invalid shape and unavailable lookups handled.")


if __name__ == "__main__":
    main()
