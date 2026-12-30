from bisect import bisect_right
from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    text: str
    x: int
    y: int


def assign_cells(spans, row_edges, column_edges):
    cells = {}
    for span in sorted(spans, key=lambda span: (span.y, span.x)):
        row = bisect_right(row_edges, span.y) - 1
        column = bisect_right(column_edges, span.x) - 1
        if 0 <= row < len(row_edges) - 1 and 0 <= column < len(column_edges) - 1:
            cells.setdefault((row, column), []).append(span.text)
    return {key: " ".join(words) for key, words in cells.items()}


def read_rows(cells, row_count):
    rows = []
    for row in range(row_count):
        description, quantity, rate, line_total = (
            cells.get((row, column), "") for column in range(4)
        )
        if not all((description, quantity, rate, line_total)):
            raise ValueError(f"missing cell on row {row + 1}")
        quantity, rate, line_total = int(quantity), int(rate), int(line_total)
        if quantity * rate != line_total:
            raise ValueError(f"amount mismatch on row {row + 1}")
        rows.append((description, quantity, rate, line_total))
    return rows


def main():
    spans = [
        Span("Priority", 55, 114), Span("handling", 45, 147),
        Span("linehaul", 115, 114), Span("After-hours", 70, 132),
        Span("2", 207, 114), Span("3000", 267, 114), Span("6000", 332, 114),
        Span("3", 207, 134), Span("2000", 267, 134), Span("6000", 332, 134),
        Span("SUBTOTAL", 70, 165), Span("12000", 330, 165),
    ]
    rows = [105, 125, 155]
    columns = [35, 175, 235, 300, 355]
    cells = assign_cells(spans, rows, columns)
    result = read_rows(cells, 2)
    assert result == [("Priority linehaul", 2, 3000, 6000),
                      ("After-hours handling", 3, 2000, 6000)]
    assert sum(row[3] for row in result) == 12_000
    print(result)

    missing_quantity = [span for span in spans if span != Span("3", 207, 134)]
    try:
        read_rows(assign_cells(missing_quantity, rows, columns), 2)
    except ValueError as error:
        assert str(error) == "missing cell on row 2"
        print(f"review: {error}")
    else:
        raise AssertionError("expected review for a missing cell")


if __name__ == "__main__":
    main()
