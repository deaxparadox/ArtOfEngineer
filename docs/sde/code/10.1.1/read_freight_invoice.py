import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

FIELDS = ("INVOICE ID", "SUBTOTAL", "TAX", "AMOUNT DUE")


def draw_invoice(path: Path, due_label: str) -> None:
    image = Image.new("L", (900, 415), color=255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=42)
    lines = [
        "ACME FREIGHT",
        "INVOICE ID: F-1042",
        "SUBTOTAL: $120.00",
        "TAX: $18.00",
        f"{due_label}: $138.00",
    ]
    for row, line in enumerate(lines):
        draw.text((40, 32 + 68 * row), line, font=font, fill=0)
    image.save(path)


def recognize(path: Path) -> str:
    completed = subprocess.run(
        ["tesseract", str(path), "stdout", "-l", "eng", "--psm", "6"],
        check=True, capture_output=True, encoding="utf-8", timeout=15,
    )
    return completed.stdout


def parse_invoice(text: str) -> tuple[str, int]:
    found = {}
    for line in text.splitlines():
        label, sep, value = line.partition(":")
        label = label.strip()
        if not sep or label not in FIELDS:
            continue
        if label in found:
            raise ValueError(f"duplicate {label}")
        found[label] = value.strip()

    for label in FIELDS:
        if label not in found:
            raise ValueError(f"missing {label}")
    if not re.fullmatch(r"F-[0-9]{4}", found["INVOICE ID"]):
        raise ValueError("invalid invoice ID")

    cents = {}
    for label in FIELDS[1:]:
        match = re.fullmatch(r"\$([0-9]+)\.([0-9]{2})", found[label])
        if match is None:
            raise ValueError(f"invalid money for {label}")
        dollars, fractional = match.groups()
        cents[label] = int(dollars) * 100 + int(fractional)

    if cents["SUBTOTAL"] + cents["TAX"] != cents["AMOUNT DUE"]:
        raise ValueError("subtotal plus tax differs from amount due")
    return found["INVOICE ID"], cents["AMOUNT DUE"]


def expect_review(text: str, expected: str) -> None:
    try:
        parse_invoice(text)
    except ValueError as error:
        assert str(error) == expected
        print(f"review: {error}")
    else:
        raise AssertionError(f"expected review for {expected}")


def main() -> None:
    with TemporaryDirectory(prefix="acme-invoice-") as directory:
        image = Path(directory) / "invoice.png"
        draw_invoice(image, "AMOUNT DUE")
        text = recognize(image)
        invoice_id, amount_due_cents = parse_invoice(text)
        assert (invoice_id, amount_due_cents) == ("F-1042", 13_800)
        print(f"{invoice_id} amount_due_cents={amount_due_cents}")
        draw_invoice(image, "BALANCE PAYABLE")
        changed_label = recognize(image)
        assert "BALANCE PAYABLE: $138.00" in changed_label
        expect_review(changed_label, "missing AMOUNT DUE")

    expect_review(text.replace("$138.00", "$136.00"),
                  "subtotal plus tax differs from amount due")
    expect_review(text + "\nAMOUNT DUE: $138.00", "duplicate AMOUNT DUE")


if __name__ == "__main__":
    main()
