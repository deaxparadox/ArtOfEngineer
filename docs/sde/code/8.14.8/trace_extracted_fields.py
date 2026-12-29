from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import date
from io import StringIO
from math import ceil, floor
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.14.7"))
from preprocess_review_page import CROP, SCALE, make_scan, ocr, prepare


@dataclass(frozen=True)
class Field:
    value: str
    source: str
    version: str
    page: int
    source_box: tuple[int, int, int, int]
    extraction_profile: str
    min_word_score: float


def source_box(box, source_width):
    left, top, right, bottom = box
    upright_left = CROP[0] + left / SCALE
    upright_right = CROP[0] + right / SCALE
    upright_top = CROP[1] + top / SCALE
    upright_bottom = CROP[1] + bottom / SCALE
    return (
        floor(source_width - upright_bottom), floor(upright_left),
        ceil(source_width - upright_top), ceil(upright_right),
    )


def extract(tsv, source_width):
    lines = defaultdict(list)
    for row in csv.DictReader(StringIO(tsv), delimiter="\t"):
        if row["level"] == "5" and row["text"].strip():
            key = tuple(row[column] for column in ("page_num", "block_num", "par_num", "line_num"))
            lines[key].append(row)

    fields = {}
    for words in lines.values():
        text = " ".join(word["text"] for word in words)
        label, separator, value = text.partition(":")
        label, value = label.casefold().strip(), value.strip()
        if label not in {"visit id", "review date", "policy revision"}:
            continue
        if not separator or not value or label in fields:
            raise ValueError("missing or conflicting extraction")

        left = min(int(word["left"]) for word in words)
        top = min(int(word["top"]) for word in words)
        right = max(int(word["left"]) + int(word["width"]) for word in words)
        bottom = max(int(word["top"]) + int(word["height"]) for word in words)
        region = source_box((left, top, right, bottom), source_width)
        score = min(float(word["conf"]) for word in words)
        fields[label] = Field(
            value, "visit-17-review-scan", "scan-v1", 1, region, "review-form-v1", score,
        )

    if set(fields) != {"visit id", "review date", "policy revision"}:
        raise ValueError("required field missing")
    if not re.fullmatch(r"visit-[0-9]+", fields["visit id"].value):
        raise ValueError("invalid visit ID")
    day = fields["review date"].value
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("invalid canonical date")
    if not re.fullmatch(r"W[0-9]+", fields["policy revision"].value):
        raise ValueError("invalid policy revision")
    return fields


def main():
    scan = make_scan()
    fields = extract(ocr(prepare(scan), format="tsv"), scan.width)
    assert [fields[key].value for key in ("visit id", "review date", "policy revision")] == [
        "visit-17", "2027-01-02", "W10",
    ]
    # A prepared rectangle with a hand-calculated inverse.
    assert source_box((0, 0, 20, 40), scan.width) == (676, 64, 696, 74)
    for key, field in fields.items():
        left, top, right, bottom = field.source_box
        assert 0 <= left < right <= scan.width and 0 <= top < bottom <= scan.height
        assert 0 <= field.min_word_score <= 100
        print(f"{key}: {field.value}, p{field.page}, source box {field.source_box}, "
              f"lowest word score {field.min_word_score:.1f}")
    assert fields["visit id"].source_box[0] > fields["policy revision"].source_box[0]


if __name__ == "__main__":
    main()
