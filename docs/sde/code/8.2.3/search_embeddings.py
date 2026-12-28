"""Embed three Guide passages and rank the eligible vectors on local CPU."""

import numpy as np
from fastembed import TextEmbedding


MODEL = "BAAI/bge-small-en-v1.5"
QUESTION = "Who clears me to come in this Saturday at Site A?"
PASSAGES = {
    "E42": "Site A temporary employee badges stay valid for thirty days.",
    "C42": "Site A contractor badges last seven days after issuance.",
    "W9": "Site A Saturday access for contractors requires approval from the shift supervisor.",
}


def unit_rows(vectors):
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.all(np.isfinite(norms) & (norms > 0)):
        raise ValueError("expected finite, nonzero embeddings")
    return matrix / norms


def rank(query, indexed_ids, documents, allowed):
    scores = documents @ query
    rows = [(source, float(score)) for source, score in zip(indexed_ids, scores, strict=True)
            if source in allowed]
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def main():
    encoder = TextEmbedding(MODEL, threads=1)
    indexed_ids = tuple(PASSAGES)
    documents = unit_rows(list(encoder.passage_embed(list(PASSAGES.values()))))
    query, = unit_rows(list(encoder.query_embed(QUESTION)))
    assert documents.shape == (3, 384) and query.shape == (384,)

    ranked = rank(query, indexed_ids, documents, {"C42", "W9", "E42"})
    restricted = rank(query, indexed_ids, documents, {"C42", "E42"})
    assert [source for source, _ in ranked] == ["W9", "C42", "E42"]
    assert [source for source, _ in restricted] == ["C42", "E42"]
    print("Index rows:", documents.shape)
    for source, score in ranked:
        print(f"{source}: {score:.4f}")
    print("Restricted candidate IDs:", [source for source, _ in restricted])


if __name__ == "__main__":
    main()
