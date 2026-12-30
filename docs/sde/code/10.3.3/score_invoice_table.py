from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree

from apted import APTED, Config

DISTANCE = Path(__file__).resolve().parents[1] / "10.3.1" / "measure_invoice_text.py"
edit_distance = run_path(str(DISTANCE))["edit_distance"]


class TableCost(Config):
    def __init__(self, structure_only):
        self.structure_only = structure_only

    def children(self, node):
        return list(node)

    def rename(self, first, second):
        if first.tag != second.tag:
            return 1
        if first.tag != "td":
            return 0
        for span in ("rowspan", "colspan"):
            if int(first.get(span, "1")) != int(second.get(span, "1")):
                return 1
        if self.structure_only:
            return 0
        first_text = first.text or ""
        second_text = second.text or ""
        length = max(len(first_text), len(second_text))
        return edit_distance(first_text, second_text) / length if length else 0


def score(reference, prediction, *, structure_only=False):
    first, second = (ElementTree.fromstring(table) for table in (reference, prediction))
    nodes = max(sum(1 for _ in first.iter()), sum(1 for _ in second.iter())) - 1
    if nodes == 0:
        raise ValueError("expected a table with rows and cells")
    distance = APTED(first, second, TableCost(structure_only)).compute_edit_distance()
    return 1 - distance / nodes


def main():
    reference = ("<table><tbody><tr><td>2</td><td>60.00</td></tr>"
                 "<tr><td>3</td><td>60.00</td></tr></tbody></table>")
    wrong_digit = reference.replace("60.00", "80.00", 1)
    merged = reference.replace("<td>2</td><td>60.00</td>", '<td colspan="2">2 60.00</td>')
    assert score(reference, reference) == 1.0
    assert score(reference, wrong_digit, structure_only=True) == 1.0
    assert abs(score(reference, wrong_digit) - (1 - 0.2 / 7)) < 1e-9
    assert score(reference, merged, structure_only=True) < 1.0
    for name, candidate in (("wrong digit", wrong_digit), ("merged cells", merged)):
        print(f"{name}: TEDS={score(reference, candidate):.4f}, "
              f"structure={score(reference, candidate, structure_only=True):.4f}")


if __name__ == "__main__":
    main()
