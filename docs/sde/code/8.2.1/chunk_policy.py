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
