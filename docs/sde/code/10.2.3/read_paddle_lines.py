from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

from paddleocr import PaddleOCR

FIXTURE = Path(__file__).resolve().parents[1] / "10.1.1" / "read_freight_invoice.py"


def read_lines(ocr, path):
    for page in ocr.predict(str(path)):
        data = page.json["res"]
        for text, score, polygon in zip(
            data["rec_texts"], data["rec_scores"], data["rec_polys"], strict=True
        ):
            yield text, float(score), polygon


def main():
    ocr = PaddleOCR(
        text_detection_model_name="PP-OCRv5_server_det",
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        device="cpu",
        cpu_threads=2,
        enable_mkldnn=False,
    )
    draw_invoice = run_path(str(FIXTURE))["draw_invoice"]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "invoice.png"
        draw_invoice(path, "AMOUNT DUE")
        lines = list(read_lines(ocr, path))
    matches = [row for row in lines if row[0] == "AMOUNT DUE: $138.00"]
    assert len(matches) == 1, lines
    text, score, polygon = matches[0]
    assert 0 <= score <= 1 and len(polygon) >= 4
    print(f"{text} polygon={polygon} recognition_score={score:.3f}")


if __name__ == "__main__":
    main()
