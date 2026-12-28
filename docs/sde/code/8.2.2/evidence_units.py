"""Assemble citable evidence from synthetic, already-parsed mixed media."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    source: str
    locator: str
    body: str


def table_row(source, page, row_number, headers, values, scope_note):
    cells = [f"{header}: {value}" for header, value in zip(headers, values, strict=True)]
    return Evidence(source, f"page {page}, data row {row_number}",
                    f"{scope_note}\n" + "\n".join(cells))


def figure(source, page, figure_id, caption, observed_text):
    return Evidence(source, f"page {page}, figure {figure_id}",
                    f"Caption: {caption}\nObserved text: {observed_text}")


@dataclass(frozen=True)
class Cue:
    segment: str
    start_ms: int
    end_ms: int
    speaker: str
    text: str


def transcript_excerpt(source, cues, anchor):
    selected = [cues[anchor]]
    if anchor:
        previous, current = cues[anchor - 1], cues[anchor]
        if previous.segment == current.segment and 0 <= current.start_ms - previous.end_ms <= 1500:
            selected.insert(0, previous)
    locator = f"{selected[0].start_ms}-{selected[-1].end_ms} ms"
    body = "\n".join(f"{cue.speaker}: {cue.text}" for cue in selected)
    return Evidence(source, locator, body)


def main():
    row = table_row("acme/handbook@42", 3, 2, ("Role", "Validity (days from issuance)"),
                    ("Contractor", "7"), "Site A badge table")
    image = figure("acme/site-map@9", 2, "east-kiosk", "East gate kiosk, Site A",
                   "SATURDAY CHECK-IN")
    cues = (
        Cue("badge", 0, 4000, "Trainer", "Bring your temporary badge."),
        Cue("approval", 12000, 15000, "Contractor", "Who approves Saturday access at Site A?"),
        Cue("approval", 15400, 19000, "Trainer", "The shift supervisor approves it."),
    )
    audio = transcript_excerpt("acme/induction@9", cues, 2)
    assert "Validity (days from issuance): 7" in row.body
    assert image.locator == "page 2, figure east-kiosk"
    assert audio.locator == "12000-19000 ms" and "Contractor:" in audio.body
    assert "temporary badge" not in transcript_excerpt("acme/induction@9", cues, 1).body
    for item in (row, image, audio):
        print(f"{item.source} | {item.locator}\n{item.body}\n")


if __name__ == "__main__":
    main()
