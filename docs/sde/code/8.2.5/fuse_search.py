"""Fuse prepared, eligible search results using reciprocal rank fusion."""

from collections import defaultdict
from math import isclose


def fuse(rankings, smoothing=60):
    if smoothing < 0:
        raise ValueError("smoothing must be nonnegative")

    scores = defaultdict(float)
    for ranking in rankings:
        seen = set()
        for position, chunk_id in enumerate(ranking, start=1):
            if chunk_id in seen:
                raise ValueError(f"duplicate result in one branch: {chunk_id}")
            seen.add(chunk_id)
            scores[chunk_id] += 1 / (smoothing + position)
    return sorted(scores.items(), key=lambda row: (-row[1], row[0]))


def main():
    lexical = ("C42", "badge-form", "W9")
    dense = ("W9", "C42", "gate-map")
    combined = fuse((lexical, dense))
    assert [source for source, _ in combined] == ["C42", "W9", "badge-form", "gate-map"]
    assert isclose(combined[0][1], 1 / 61 + 1 / 62)
    assert isclose(combined[1][1], 1 / 63 + 1 / 61)
    assert [source for source, _ in fuse((lexical,))][:2] == ["C42", "badge-form"]
    for source, score in combined:
        print(f"{source}: {score:.6f}")


if __name__ == "__main__":
    main()
