<a id="topic-8-14-8"></a>
# 8.14.8 Structured extraction and provenance

OCR has read the sideways `visit-17` form. Guide now has a string with a date, a policy revision, and a visit ID. The review interface needs typed fields it can display and a way to show exactly where each came from. A bare `2027-01-02` cannot tell the reviewer whether it came from the requested date, a footer, or a different document.

## 8.14.8.1 Validate the field and keep its evidence together

**Structured extraction** converts source observations into fields with a known schema. Define keys, expected formats, and what to do when a required value is missing or ambiguous. The fixture recognizes three labels and rejects conflicting or missing values. A valid date parses into a calendar day. A routine checking `W[0-9]+` can establish the expected revision spelling. The policy catalog still determines which revision is authoritative.

**Provenance** is a record of where the extracted value came from and what produced it. At minimum, retain a source and its immutable version, page or time range, region, parser or extraction configuration, and enough source material for authorized review. A text quote and bounding box can support a claim. A confidence score, an estimate from the recognition system, can help prioritize inspection. It does not establish the correctness or authority of that field.

## 8.14.8.2 Map one line back through the transform

Tesseract can emit tab-separated records containing word text and bounding rectangles. Guide groups word rows by page, block, paragraph, and line. It takes the union of the word rectangles for one label and value. The result is in the resized crop coordinate system. Each field carries an extraction profile ID and the lowest Tesseract word score from its line. That score can direct attention to a weak part of the line and is not a calibrated probability of correctness.

Use the inverse operations in reverse order. Divide by two to undo scaling and add the crop’s upper-left offsets to recover upright page coordinates. The source scan was rotated clockwise. With rectangles represented by half-open edges and the original scan width `W`, its horizontal edge coordinate is `W - y` from the upright page, and its vertical coordinate is the upright `x`. Since the horizontal mapping reverses edge order, use the upright bottom for the new left edge. Round lower bounds down and upper bounds up so pixels near the edge remain included.

```python
upright_left = CROP[0] + left / SCALE
upright_top = CROP[1] + top / SCALE
# Reverse rotation after undoing scaling and cropping.
```

For the hand-check rectangle `(0, 0, 20, 40)`, the upright rectangle is `(64, 64, 74, 84)`. The original scan width is 760. Its source rectangle is `(676, 64, 696, 74)`. The lab tests that known inversion and compares the relative locations of OCR-derived lines after the rotation.

Run [trace_extracted_fields.py](code/8.14.8/trace_extracted_fields.py) with the same Python 3.13, Pillow, and Tesseract setup as [8.14.7](QA-8.14.7-image-and-page-preprocessing.md#topic-8-14-7). On the pinned synthetic page the date comes from page 1 with source box `(476, 98, 503, 546)`. It is tall on the original scan because the line runs vertically there. The code checks all three values and that each rectangle lies within the original image boundaries. Other versions can return slightly different word boxes.

```python file=trace_extracted_fields.py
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
```

## 8.14.8.3 Try two dates on the same form

One line says “Review date: 2027-01-02” and another line with the same label says “Review date: 2027-01-09.” Both look clear and both dates parse. What should Guide return?

**Worked answer.** Keep the conflict and its locations for review. A schema can require one valid date and still have no authority to resolve conflicting values. Present both sources and the intended action before relying on a selected date for a draft.

## Sources

- Tesseract documents TSV output with recognized words and layout coordinates. [Command Line Usage, TSV output](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html#tsv-output)
- Microsoft describes field evidence, text spans, and bounding regions in document extraction. [Analyze document response](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/concept/analyze-document-response?view=doc-intel-4.0.0)
- W3C describes entities and derivations that preserve evidence lineage. [PROV Data Model](https://www.w3.org/TR/prov-dm/)

Verified on: 2026-12-29
