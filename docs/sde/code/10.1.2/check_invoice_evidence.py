from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    text: str
    page: int
    block: str
    box: tuple[int, int, int, int]


@dataclass(frozen=True)
class Proposal:
    raw: str
    label_id: str
    value_id: str


def check_due(spans: dict[str, Span], proposal: Proposal) -> Span:
    label = spans.get(proposal.label_id)
    value = spans.get(proposal.value_id)
    if label is None or value is None:
        raise ValueError("unknown evidence ID")
    if label.text not in ("AMOUNT DUE", "BALANCE PAYABLE"):
        raise ValueError("unsupported due label")
    if label.page != value.page or label.block != "current" or value.block != "current":
        raise ValueError("evidence is outside current charges")

    _, label_top, label_right, label_bottom = label.box
    value_left, value_top, _, value_bottom = value.box
    vertical_overlap = min(label_bottom, value_bottom) - max(label_top, value_top)
    if value_left < label_right or vertical_overlap <= 0:
        raise ValueError("value is not on the label's row to its right")
    if proposal.raw != value.text:
        raise ValueError("proposed amount differs from OCR evidence")
    return value


def main() -> None:
    spans = {
        "p1-a": Span("BALANCE PAYABLE", 1, "current", (50, 720, 190, 742)),
        "p1-b": Span("$138.00", 1, "current", (218, 720, 288, 742)),
        "p1-c": Span("AMOUNT DUE", 1, "previous", (515, 720, 618, 742)),
        "p1-d": Span("$238.00", 1, "previous", (650, 720, 720, 742)),
        "p1-e": Span("$18.00", 1, "current", (218, 678, 283, 700)),
    }
    proposed = Proposal("$138.00", "p1-a", "p1-b")
    verified = check_due(spans, proposed)
    assert verified == spans["p1-b"]
    print(f"supported by OCR: {verified.text} on page {verified.page}")

    for proposal, expected in (
        (Proposal("$238.00", "p1-c", "p1-d"), "evidence is outside current charges"),
        (Proposal("$238.00", "p1-a", "p1-d"), "evidence is outside current charges"),
        (Proposal("$18.00", "p1-a", "p1-e"), "value is not on the label's row to its right"),
        (Proposal("$136.00", "p1-a", "p1-b"), "proposed amount differs from OCR evidence"),
        (Proposal("$138.00", "p1-a", "p1-x"), "unknown evidence ID"),
    ):
        try:
            check_due(spans, proposal)
        except ValueError as error:
            assert str(error) == expected
            print(f"review: {error}")
        else:
            raise AssertionError(f"expected review for {expected}")


if __name__ == "__main__":
    main()
