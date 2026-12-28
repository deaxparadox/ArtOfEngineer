<a id="topic-8-2-2"></a>
# 8.2.2 Semantically coherent chunks for mixed tables, images, and audio

Acme's Site A packet has a badge table, a map, and an induction recording. Guide retrieves a table row containing `Contractor | 7`, the words `SATURDAY CHECK-IN` read from an image, and an audio transcript saying “The shift supervisor approves it.” All three fragments are relevant. Each is missing a piece the user needs to interpret it.

## 8.2.2.1 Keep the associations that carry meaning

A **semantically coherent** chunk preserves enough information to interpret its central claim in context. In [8.2.1](QA-8.2.1-ingestion-and-chunk-strategies.md#topic-8-2-1), a heading carried the role. In a table, a column header can carry the unit and the starting event. `7` under “Validity (days from issuance)” answers a different question from `7` under “Renewal requests this month.” Attach the row's actual header path, applicable footnote or unit, and table identity before asking retrieval or generation to interpret it. Handle merged headers and repeated page headers based on the extracted grid. When a question compares rows or asks for an aggregate, a bounded table group or a structured lookup can be more useful than an isolated row. Preserve row and column identities so an exact calculation or citation can be checked later.

**Optical character recognition** (OCR) extracts text from pixels. It might recover `SATURDAY CHECK-IN` from the map without preserving which building the arrow points toward. Keep the image or crop attached to an original figure and page location, with a reliable caption or layout relation. Index the extracted text or a description to make the figure findable. When the answer depends on the arrow, legend, or position, inspect or send the authorized original region in a workflow that can interpret it. A generated description helps search the figure and can still omit spatial detail. Preserve the difference between observed text, generated description, and verified facts. Layout-aware parsing work such as Docling's illustrates why document structure belongs in extraction.

**Automatic speech recognition** (ASR) produces a transcript. Its text can be indexed while retaining the recording identity, speaker labels where reliable, and time intervals. In the example below, the answer's “it” refers to a question four-tenths of a second earlier in the same annotated exchange. Return the bounded question and answer together, and let readers trace both back to a precise interval. A pause, topic change, or different recording can break that relationship. For a critical name or number, check the original audio or approved transcript when confidence or the transcript's provenance is weak.

| Evidence type | Preserve in the retrieved unit | Citation points back to |
| --- | --- | --- |
| Table | Row values with headers, units, and applicable scope notes | Source revision, table and row or cells |
| Image | Observed text or caption with the source region and necessary legend | Source revision, page, figure or region |
| Recording | Relevant turns, speaker context and timing | Recording version and time range |

Treat each associated piece as part of the same authorization check. A public figure caption does not make a separately restricted image or attachment eligible. A parser can attach multiple candidates to a table or figure. Verify uncertain associations and identify missing cross-references instead of filling them with a guess. Keep immutable source locations beside any search-only representation so the answer can cite original evidence rather than an enrichment summary.

## 8.2.2.2 Build the smallest usable unit for each item

The local fixture starts after extraction. `Evidence` holds a source version, a locator, and a text rendering for search or context assembly. In `table_row`, pair each header with its column value. `zip(..., strict=True)` raises if a header or cell is missing instead of silently dropping the unmatched item. The rendered second row now reads `Validity (days from issuance): 7` under the correct role and site. `figure` labels the caption separately from observed text and keeps a figure locator. A real pipeline would also retain crop coordinates or a link to the authorized original asset.

For the transcript, start at the relevant answer and look back one turn. This fragment takes the previous turn only if it belongs to the same annotated exchange and the gap is at most 1,500 milliseconds. Here `15,400 - 15,000 = 400`, so the contractor's question is prepended. The unrelated badge cue belongs to a different exchange and stays outside the excerpt. These boundaries are inputs to the fixture. Production segmentation and speaker assignment need their own evaluation.

```python
if previous.segment == current.segment and 0 <= current.start_ms - previous.end_ms <= 1500:
    selected.insert(0, previous)
```

Run `python code/8.2.2/evidence_units.py` with Python 3.13. The example uses synthetic table cells, image text, and timestamped cues. It demonstrates assembly and citation, with no image extraction or transcription step. [evidence_units.py](code/8.2.2/evidence_units.py)

```python file=evidence_units.py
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
```

The run produced the cited table row, an East gate figure, and `12000-19000 ms` of the induction recording. Test production chunks against the questions they should support. A figure result can rank first and still fail when the retrieved representation has dropped its legend. For a table lookup, assert that the role, unit, and starting event survive the conversion. Measure coverage at the final model context as well as at retrieval, because context trimming can lose the very relation the parser retained.

## 8.2.2.3 Try it when the caption is correct and the answer is wrong

A revised site map has two gate arrows. The caption correctly says “Saturday access points,” and OCR reads both labels. The model tells contractors to use the east gate, but the contractor-only legend was outside the retrieved crop. Where would you fix the workflow?

**Worked answer.** Attach the relevant legend and region to the figure's evidence unit or fetch them with the authorized parent. Verify the relationship between the arrow and the contractor category before rendering the answer. A higher similarity score for the caption cannot recreate a missing relationship. Once Guide has meaningful units, the next step is to compare a question to them at search time.

## Sources

- Auer et al., 2024. Describes converting documents while preserving layout and table structure. [Docling Technical Report](https://arxiv.org/abs/2408.09869)
- W3C Candidate Recommendation Draft, May 2026. Specifies timed cues and voice annotations that illustrate preserving transcript intervals and speakers. [WebVTT: The Web Video Text Tracks Format](https://www.w3.org/TR/webvtt1/)
- Describes structure-aware extraction and chunk sizing for retrieval. [Chunk documents for vector search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents)

Verified on: 2026-12-28
