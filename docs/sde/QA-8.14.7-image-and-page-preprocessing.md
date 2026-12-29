<a id="topic-8-14-7"></a>
# 8.14.7 Image/page preprocessing

The coordinator uploads a sideways scan of the `visit-17` review sheet. Guide needs a visit ID, a date, and a policy reference. The recognizer expects upright text in a single block. Nothing about the printed values has changed, yet their pixels now run in the wrong direction.

## 8.14.7.1 Choose extraction per page

A digital PDF may already contain a usable text layer. Start by checking its quality and reading order and retaining its page locations. A scanned page may contain only pixels and need **optical character recognition**, or **OCR**, which estimates text from a rendered image. Mixed PDFs may need both paths. Preserve the original and record page identity so later review can resolve exact evidence.

For image input, normalize orientation from reliable metadata or a verified orientation step. **Deskewing** corrects a small tilt within an upright page. It solves a different geometric problem from rotating a sideways scan. Cropping keeps the intended region of interest, such as the field block, while retaining anything needed to interpret labels and values. Grayscale and contrast normalization can help when ink is faint, and resizing can give a recognizer a more favorable character scale. Test these changes independently: thresholding can lose light punctuation, cropping can remove labels or footnotes, and interpolating a small image cannot recover detail that was never captured.

## 8.14.7.2 Change the pixels and compare recognition

The lab draws a synthetic one-page form in grayscale and rotates it clockwise by a known 90 degrees. A matching counterclockwise operation restores it. The predefined crop starts at pixel `(64, 64)` in the upright page and ends at `(900, 480)`. Pillow remaps the contrast within that crop and makes its width and height twice as large using Lanczos resampling, an interpolation method. The processed dimensions are 1,672 by 832 pixels. Both the raw and processed inputs are passed to the same Tesseract 5 recognition configuration. Page segmentation mode 6 assumes a single uniform block of text.

```python
upright = scan.transpose(Image.Transpose.ROTATE_90)
region = ImageOps.autocontrast(upright.crop(CROP))
return region.resize((region.width * SCALE, region.height * SCALE), Image.Resampling.LANCZOS)
```

Run [preprocess_review_page.py](code/8.14.7/preprocess_review_page.py) with Python 3.13, Pillow 12.2.0, DejaVu Sans, and the Tesseract command with English data. The recorded run used Tesseract 5.3.4. The upright orientation is known in the fixture. The script tests the raw scan, a rotation-only variant, and the full pipeline. It counts complete matches after normalizing case and punctuation.

```python file=preprocess_review_page.py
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
```

The sideways input matched zero of three fields. The rotation-only and full variants each matched all three. This trace supports the value of fixing orientation for the fixture and does not show an added recognition gain from cropping, contrast, or scaling here. The full path is retained to practice recording transforms and mapping coordinates back to the original page. Test other forms, lighting, and resolutions before standardizing such a pipeline.

## 8.14.7.3 Try tighter cropping

A tighter crop keeps “2027-01-02” but drops the field label. Did it preserve the evidence?

**Worked answer.** It preserved a date. The label is the evidence that the date refers to the review. Keep both together and retain their position in the original page. The extraction step can then return a typed field with a location someone can verify.

## Sources

- Tesseract discusses rescaling, deskewing, borders, and page segmentation. [Improving the quality of the output](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
- Pillow 12.2.0 documents its image operations and contrast normalization interface. [ImageOps reference](https://github.com/python-pillow/Pillow/blob/12.2.0/docs/reference/ImageOps.rst)
- PyMuPDF describes native text extraction and the effects of page ordering. [Text recipes](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)

Verified on: 2026-12-29
