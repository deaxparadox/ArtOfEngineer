import csv
import subprocess
from collections import defaultdict
from io import StringIO
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

FIXTURE = Path(__file__).resolve().parents[1] / "10.1.1" / "read_freight_invoice.py"


def read_lines(image):
    result = subprocess.run(
        ["tesseract", str(image), "stdout", "-l", "eng", "--psm", "6",
         "-c", "tessedit_create_tsv=1"],
        check=True, capture_output=True, encoding="utf-8", timeout=20,
    )
    lines = defaultdict(list)
    for row in csv.DictReader(StringIO(result.stdout), delimiter="\t"):
        if row["level"] != "5" or not row["text"].strip():
            continue
        key = tuple(int(row[field]) for field in ("page_num", "block_num", "par_num", "line_num"))
        left, top, width, height = (int(row[field]) for field in ("left", "top", "width", "height"))
        box = (left, top, left + width, top + height)
        word = (int(row["word_num"]), row["text"], box, float(row["conf"]))
        lines[key].append(word)
    return lines


def main():
    draw_invoice = run_path(str(FIXTURE))["draw_invoice"]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "invoice.png"
        draw_invoice(path, "AMOUNT DUE")
        lines = read_lines(path)
    matches = []
    for words in lines.values():
        ordered = sorted(words)
        if " ".join(word[1] for word in ordered) == "AMOUNT DUE: $138.00":
            matches.append(ordered[-1])
    assert len(matches) == 1
    _, text, box, score = matches[0]
    left, top, right, bottom = box
    assert 0 <= left < right <= 900 and 0 <= top < bottom <= 415
    assert 0 <= score <= 100
    print(f"{text} box={box} word_score={score:.2f}")


if __name__ == "__main__":
    main()
