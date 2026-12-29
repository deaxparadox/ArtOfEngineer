from enum import StrEnum


class Route(StrEnum):
    LOOKUP = "lookup_policy"
    DRAFT = "prepare_review"
    CLARIFY = "clarify"


WIRE_ROUTES = {
    "provider-v1": {"lookup": Route.LOOKUP, "draft": Route.DRAFT, "clarify": Route.CLARIFY},
    "provider-v2": {"POLICY_READ": Route.LOOKUP, "PROPOSE_DRAFT": Route.DRAFT,
                    "NEED_INPUT": Route.CLARIFY},
}


def normalize(version, event):
    routes = WIRE_ROUTES[version]
    kind = event.get("kind")
    if kind in ("refusal", "incomplete"):
        return kind, None
    if kind != "complete" or set(event) != {"kind", "label"}:
        raise ValueError("invalid completed response shape")
    label = event["label"]
    if not isinstance(label, str) or label not in routes:
        raise ValueError("unknown provider route label")
    return "complete", routes[label]


def main():
    first = normalize("provider-v1", {"kind": "complete", "label": "lookup"})
    second = normalize("provider-v2", {"kind": "complete", "label": "POLICY_READ"})
    assert first == second == ("complete", Route.LOOKUP)
    assert normalize("provider-v2", {"kind": "incomplete"}) == ("incomplete", None)
    assert normalize("provider-v2", {"kind": "refusal"}) == ("refusal", None)
    try:
        normalize("provider-v2", {"kind": "complete", "label": "APPROVE_ENTRY"})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown route passed the compatibility adapter")
    print("both versions normalize to:", first[1])
    print("unsupported label rejected; refusal and incomplete kept distinct")


if __name__ == "__main__":
    main()
