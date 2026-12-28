"""Rank a few hand-assigned vectors in Guide's synthetic retrieval fixture."""

from dataclasses import dataclass, replace
from math import hypot, isclose


@dataclass(frozen=True)
class Passage:
    source: str
    space: str
    vector: tuple[float, ...]


def cosine(left, right):
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    denominator = hypot(*left) * hypot(*right)
    if denominator == 0:
        raise ValueError("zero vector has no direction")
    return numerator / denominator


def rank(query, space, passages, allowed_sources):
    scores = []
    for passage in passages:
        if passage.source not in allowed_sources:
            continue
        if passage.space != space:
            raise ValueError(f"incompatible embedding space for {passage.source}")
        scores.append((passage.source, cosine(query, passage.vector)))
    return sorted(scores, key=lambda row: row[1], reverse=True)


def main():
    query = (3.0, 1.0, 0.0)
    w9 = Passage("W9", "guide-toy-v1", (2.0, 1.0, 0.0))
    c42 = Passage("C42", "guide-toy-v1", (1.0, 0.0, 3.0))
    other = Passage("other-site-W9", "guide-toy-v1", (6.0, 2.0, 0.0))
    assert isclose(cosine(query, other.vector), 1.0)
    ranked = rank(query, "guide-toy-v1", (w9, c42, other), {"C42", "W9"})
    assert [source for source, _ in ranked] == ["W9", "C42"]
    assert isclose(ranked[0][1], 7 / (50 ** 0.5))
    assert isclose(ranked[1][1], 0.30)
    for source, score in ranked:
        print(f"{source}: {score:.4f}")

    wrong_space = replace(w9, space="guide-toy-v2")
    try:
        rank(query, "guide-toy-v1", (wrong_space,), {"W9"})
    except ValueError as error:
        assert "incompatible embedding space" in str(error)
    else:
        raise AssertionError("accepted a vector from a different space")


if __name__ == "__main__":
    main()
