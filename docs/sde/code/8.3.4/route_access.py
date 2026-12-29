"""Route normalized requests before any evidence is fetched."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    evidence_needed: tuple[str, ...]
    has_visit: bool
    has_site_and_date: bool
    wants_draft: bool = False


def route(request):
    allowed = {"badge", "policy"}
    needed = set(request.evidence_needed)
    if not needed or not needed <= allowed:
        return ("clarify",)
    if ("badge" in needed or request.wants_draft) and not request.has_visit:
        return ("clarify_visit",)
    if ("policy" in needed or request.wants_draft) and not request.has_site_and_date:
        return ("clarify_site_date",)
    if request.wants_draft:
        return ("review_workflow",)
    return tuple(name for name in ("badge", "policy") if name in needed)


def main():
    requests = (
        Request(("badge",), True, True),
        Request(("policy",), False, True),
        Request(("badge", "policy"), True, True),
        Request(("badge", "policy"), False, True),
        Request(("badge", "policy"), True, True, wants_draft=True),
    )
    results = tuple(route(request) for request in requests)
    assert results == (
        ("badge",), ("policy",), ("badge", "policy"),
        ("clarify_visit",), ("review_workflow",),
    )
    assert route(Request(("open_gate",), True, True)) == ("clarify",)
    for result in results:
        print(result)


if __name__ == "__main__":
    main()
