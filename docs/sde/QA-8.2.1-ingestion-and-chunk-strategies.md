<a id="topic-8-2-1"></a>
# 8.2.1 Ingestion and chunk strategies

Guide finds the access handbook when a contractor asks how long a badge lasts. The extracted answer reads “valid for seven days after issuance,” but the words identifying contractors were at the end of the preceding search result. The next paragraph concerns temporary employees and says thirty days. Guide has a document and two plausible numbers. It needs a smaller piece of evidence that preserves which rule applies to whom.

## 8.2.1.1 Build the evidence Guide will search

**Retrieval-augmented generation** (RAG) finds relevant external evidence for a question and supplies selected evidence to the answer model. The material has to be discoverable before the question arrives. **Ingestion** reads authorized sources, extracts their content and structure, and prepares records for an index, the data structure used to find them efficiently. A **chunk** is a piece of source material prepared for retrieval. Its **metadata** identifies where it came from and which version and scope apply. In Guide, keep the tenant, source identity, revision, heading, original location, effective dates, and permission linkage. ACLs, or access control lists, describe who can see resources. Preserve the source relationship for each child record so the system can verify access before using its contents.

```text
Source -> extract layout and metadata -> chunks -> index
Query  -> retrieve eligible chunks -> select -> answer
```

The ingestion path must handle repeated deliveries and subsequent changes. Assign each extracted revision and chunk a stable identity. A retry of the same ingestion should replace or confirm the same records. Build and verify a new revision before switching the active index view, and retire superseded chunks from current retrieval. Historical revisions can remain available for explicit as-of queries under their access rules. A deleted source or revoked grant needs its own removal or restriction process. While the index catches up, enforce the authoritative access and freshness rules described in [6.10.5](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5). During diagnosis, compare what the parser extracted, what the index serves, and which chunk IDs reached the model.

## 8.2.1.2 Choose boundaries from the question the chunk must answer

The whole handbook is easy to index as one large object, but then a query about a single badge rule retrieves hours-of-operation text and other roles alongside it. A **fixed-size** splitter makes the units smaller by taking a window of characters or model tokens. It works on plain text and gives a predictable upper bound. A window edge can still separate the duration from the qualifier that makes it applicable. **Overlap** repeats part of a preceding chunk in the next chunk. It may preserve a sentence split near a boundary. It also repeats material in storage, embedding work, and candidate lists. Deduplicate overlapping results where repetition would displace other evidence.

For the handbook, first keep the `contractors` heading attached to its content. Use headings, paragraphs, and sentences as preferred boundaries, breaking larger units only as needed to fit. A **recursive splitter** tries broad delimiters before narrower ones. A **semantic splitter** uses signals such as changes in meaning between adjacent passages to propose boundaries. Both still need explicit size and source constraints. Guide can also index a small child chunk for search and fetch a bounded parent section for context when the child contains a pointer or depends on its heading. Recheck the parent scope before adding it. Compare strategies by whether they bring `C42` and `W9` together for the authorized two-part question. Use the evidence checks from [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2).

## 8.2.1.3 Pack the contractor section without losing its identity

The exercise receives already-extracted blocks. A block is a complete small rule or paragraph. A `Section` holds one scope, so a contractor chunk cannot absorb a block from the adjacent employee section. Use a 72-character body budget to make the example small. This count is an exercise convenience. Use the serving tokenizer and count any rendered heading and metadata when budgeting actual model input, as in [8.1.1](QA-8.1.1-tokens.md#topic-8-1-1).

The cursor `start` identifies the first block in a candidate chunk. `end` is exclusive, so `blocks[start:end]` includes `start` and stops before `end`. The first chunk fits blocks zero and one. Adding block two would exceed the limit. With overlap on, the second chunk can fit block one again alongside the new block two. If this pair were too big, the second chunk would start at two. This test ensures each new chunk advances past earlier content and avoids spending a whole chunk on overlap alone.

```python
if overlap and len(" ".join(blocks[end - 1:end + 1])) <= max_chars:
    start = end - 1
else:
    start = end
```

Run `python code/8.2.1/chunk_policy.py` with Python 3.13. In the fixture, the tuple key includes the original section and the block range. The checks include a changed document revision and a comparison with overlap disabled. The example handles neither raw document parsing nor publication to a live index. In production, validate stable section identifiers and add a chunk-policy version when changing extraction or boundaries for the same source revision. [chunk_policy.py](code/8.2.1/chunk_policy.py)

```python file=chunk_policy.py
"""Chunk already-extracted policy sections without crossing scope boundaries."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Section:
    tenant: str
    document: str
    revision: int
    heading: str
    role: str
    blocks: tuple[str, ...]


@dataclass(frozen=True)
class Chunk:
    key: tuple[str, str, int, str, int, int]
    role: str
    text: str


def chunk_section(section, max_chars, *, overlap=False):
    if max_chars <= 0 or any(not block or len(block) > max_chars for block in section.blocks):
        raise ValueError("split oversized blocks upstream or fix the extracted section")

    chunks = []
    start = 0
    blocks = section.blocks
    while start < len(blocks):
        end = start + 1
        while end < len(blocks) and len(" ".join(blocks[start:end + 1])) <= max_chars:
            end += 1
        key = (section.tenant, section.document, section.revision, section.heading, start, end)
        chunks.append(Chunk(key, section.role, " ".join(blocks[start:end])))
        if end == len(blocks):
            break

        # Repeat one block only when the next new block still fits.
        if overlap and len(" ".join(blocks[end - 1:end + 1])) <= max_chars:
            start = end - 1
        else:
            start = end
    return chunks


def main():
    contractor = Section("acme", "handbook", 42, "contractors", "contractor", (
        "Badges last seven days after issuance.",
        "Renewals use a separate form.",
        "Report lost badges to the help desk.",
    ))
    employee = Section("acme", "handbook", 42, "employees", "employee", (
        "Temporary employees receive badges valid for thirty days.",
    ))
    chunks = chunk_section(contractor, 72, overlap=True)
    assert [item.key[-2:] for item in chunks] == [(0, 2), (1, 3)]
    assert [item.key[-2:] for item in chunk_section(contractor, 72)] == [(0, 2), (2, 3)]
    assert all(item.role == "contractor" and "employees" not in item.text for item in chunks)
    assert chunk_section(employee, 72)[0].role == "employee"
    updated = chunk_section(replace(contractor, revision=43), 72, overlap=True)
    assert updated[0].key != chunks[0].key
    for chunk in chunks:
        print(f"{chunk.key}: {chunk.text}")


if __name__ == "__main__":
    main()
```

The run produced contractor ranges `[0, 2)` and `[1, 3)`. Disabling overlap changed the latter to `[2, 3)`. The employee section stayed separate in both cases. Keeping source locations on each record makes this test about preserved evidence, which is the property Guide needs after a change in chunk size.

## 8.2.1.4 Try it when the rule only appears in the heading

The heading says “Site A contractors,” and a paragraph beneath it says “Valid for seven days after issuance.” If you index just the paragraph body and its page number, what can Guide verify from the returned chunk?

**Worked answer.** It can read the duration and starting event. Establishing who the rule applies to requires the heading or equivalent trusted scope metadata. Carry the heading into the searchable or rendered record, or resolve it through a bounded authorized parent lookup. Test the neighboring employee rule as a distractor. A similar loss happens with a table row whose heading carries the units, or with an image whose caption carries the exception.

## Sources

- Lewis et al., 2020. Establishes retrieval-conditioned generation using an external document collection. [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- Microsoft describes fixed-size, structure-aware, and semantic chunking and overlap trade-offs. [Chunk documents for vector search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents)
- Anthropic illustrates adding document context to chunks that lose meaning when separated from the whole source. [Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval)

Verified on: 2026-12-28
