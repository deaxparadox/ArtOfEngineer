from io import BytesIO
from itertools import batched
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

from PIL import Image, ImageFilter

FIXTURE = Path(__file__).resolve().parents[1] / "10.1.1" / "read_freight_invoice.py"


def rotate(image, angle):
    return image.rotate(angle, resample=Image.Resampling.BICUBIC,
                        expand=True, fillcolor=255)


def row_projection_score(image):
    foreground = image.point(lambda pixel: 1 if pixel < 128 else 0)
    counts = (sum(row) for row in batched(foreground.tobytes(), image.width))
    return sum(count * count for count in counts)


def clean_scan(image):
    filtered = image.filter(ImageFilter.MedianFilter(3))
    candidates = ((angle, rotate(filtered, angle)) for angle in range(-6, 7))
    correction, corrected = max(candidates, key=lambda item: row_projection_score(item[1]))
    return correction, corrected


def main():
    draw_invoice = run_path(str(FIXTURE))["draw_invoice"]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "invoice.png"
        draw_invoice(path, "AMOUNT DUE")
        with Image.open(path) as source:
            tilted = rotate(source, 5)

    tilted.putpixel((8, 8), 0)
    assert tilted.filter(ImageFilter.MedianFilter(3)).getpixel((8, 8)) == 255
    correction, corrected = clean_scan(tilted)
    assert correction == -5
    print(f"corrective rotation: {correction} degrees")

    samples = []
    for dpi in (150, 300):
        with BytesIO() as output:
            corrected.save(output, format="PNG", dpi=(dpi, dpi))
            output.seek(0)
            with Image.open(output) as image:
                samples.append((image.size, image.tobytes()))
    assert samples[0] == samples[1]
    print("150 and 300 DPI tags: identical pixel dimensions and values")


if __name__ == "__main__":
    main()
