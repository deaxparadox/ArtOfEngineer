from pathlib import Path
import os
import re
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LINES = (
    "Site A review",
    "Visit ID: visit-17",
    "Review date: 2027-01-02",
    "Policy revision: W10",
)
CROP = (64, 64, 900, 480)
SCALE = 2


def make_scan():
    upright = Image.new("L", (1_000, 760), color=232)
    font = ImageFont.truetype(FONT, 36)
    draw = ImageDraw.Draw(upright)
    for index, line in enumerate(LINES):
        draw.text((95, 110 + 70 * index), line, fill=54, font=font)
    return upright.transpose(Image.Transpose.ROTATE_270)


def prepare(scan):
    upright = scan.transpose(Image.Transpose.ROTATE_90)
    region = ImageOps.autocontrast(upright.crop(CROP))
    return region.resize((region.width * SCALE, region.height * SCALE), Image.Resampling.LANCZOS)


def ocr(image, *, format=None):
    executable = os.environ.get("GUIDE_TESSERACT", "tesseract")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "review.png"
        image.save(path, dpi=(300, 300))
        command = [executable, str(path), "stdout", "-l", "eng", "--oem", "1", "--psm", "6"]
        if format is not None:
            command.append(format)
        result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=20)
        return result.stdout


def normalize(text):
    return " ".join(re.findall(r"[a-z0-9-]+", text.lower()))


def main():
    scan = make_scan()
    prepared = prepare(scan)
    baseline = normalize(ocr(scan))
    rotated = normalize(ocr(scan.transpose(Image.Transpose.ROTATE_90)))
    changed = normalize(ocr(prepared))
    expected = [normalize(line) for line in LINES[1:]]
    assert all(line in changed for line in expected)
    print("source size:", scan.size, "prepared size:", prepared.size)
    for label, text in (("raw", baseline), ("rotation only", rotated), ("full", changed)):
        print(f"{label}: {sum(line in text for line in expected)}/{len(expected)} complete fields")
    print("prepared result:", changed)


if __name__ == "__main__":
    main()
