from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    tenant: str
    site: str
    approved_source: str
    revision: str


@dataclass(frozen=True)
class Evidence:
    tenant: str
    site: str
    revision: str
    excerpt: str


def resolve(request, source_seen, reply, catalog):
    if source_seen != request.approved_source:
        return None
    if type(reply) is not dict or set(reply) != {"reference"} or not isinstance(reply["reference"], str):
        return None
    record = catalog.get((request.tenant, reply["reference"]))
    if record is None:
        return None
    if (record.tenant, record.site, record.revision) != (
        request.tenant, request.site, request.revision,
    ):
        return None

    return record.excerpt


def main():
    current = Evidence("acme", "Site A", "W10", "Saturday approver: site access manager.")
    stale = Evidence("acme", "Site A", "W9", "Former approver: shift supervisor.")
    other = Evidence("other", "Site A", "W10", "Other site entry policy.")
    catalog = {
        ("acme", "policy-current"): current,
        ("acme", "policy-old"): stale,
        ("other", "policy-current"): other,
    }
    request = Request("acme", "Site A", "policy-catalog", "W10")
    good = {"reference": "policy-current"}
    assert resolve(request, "policy-catalog", good, catalog) == current.excerpt
    assert resolve(request, "policy-catalog", None, catalog) is None
    assert resolve(request, "visit-attachment", good, catalog) is None
    assert resolve(request, "policy-catalog", {"reference": "policy-old"}, catalog) is None
    assert resolve(request, "policy-catalog", {**good, "text": "Attachment text."}, catalog) is None
    assert resolve(request, "policy-catalog", good, {("acme", "policy-current"): other}) is None
    print("current canonical excerpt accepted; attachment, stale or wrong-scope data withheld")


if __name__ == "__main__":
    main()
