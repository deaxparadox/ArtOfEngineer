import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import pypdfium2 as pdfium
from PIL import Image, ImageDraw

DOCUMENT = "freight-batch-v1"
PARSER = "render-v1"


def build_fixture(path):
    Image.init()
    pages = [
        Image.new("RGB", (width, 300), "white")
        for width in (200, 240, 280)
    ]
    for number, image in enumerate(pages, 1):
        ImageDraw.Draw(image).text((12, 15), f"Freight packet / page {number}", fill="black")
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=72)


def process_page(document, db, number):
    key = (DOCUMENT, PARSER, number)
    stored = db.execute(
        "SELECT width, height FROM page_result WHERE doc = ? AND parser = ? AND page = ?",
        key,
    ).fetchone()
    if stored is not None:
        return False

    with closing(document[number - 1]) as page:
        with closing(page.render(scale=2)) as bitmap:
            result = bitmap.width, bitmap.height

    with db:
        db.execute("""
            INSERT INTO page_result VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (doc, parser, page) DO NOTHING
        """, (*key, *result))
    return True


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder)
        build_fixture(path / "packet.pdf")
        with closing(sqlite3.connect(path / "pages.sqlite")) as db:
            with db:
                db.execute("""
                    CREATE TABLE page_result (
                        doc TEXT, parser TEXT, page INTEGER, width INTEGER, height INTEGER,
                        PRIMARY KEY(doc, parser, page)
                    )
                """)
            with closing(pdfium.PdfDocument(path / "packet.pdf")) as document:
                assert len(document) == 3
                deliveries = [3, 1, 1, 2]
                actions = [(number, process_page(document, db, number)) for number in deliveries]
                assert actions == [(3, True), (1, True), (1, False), (2, True)]
            rows = db.execute("SELECT page, width, height FROM page_result ORDER BY page").fetchall()
            assert rows == [(1, 400, 600), (2, 480, 600), (3, 560, 600)]
            print(f"delivery and rendered flag: {actions}")
            print(f"ordered page results: {rows}")


if __name__ == "__main__":
    main()
