<a id="topic-8-2-3"></a>
# 8.2.3 Embeddings and cosine similarity

The contractor asks who “clears me to come in” on Saturday. The reviewed `W9` chunk says “requires approval from the shift supervisor.” The words differ even though the passage answers the question. In [8.1.4](QA-8.1.4-embeddings.md#topic-8-1-4) we ranked hand-assigned vectors. Now build and query a small index from the actual passage text.

## 8.2.3.1 Keep the vectors attached to their evidence

During ingestion, pass each versioned chunk's searchable text through an embedding model. This example uses the English BGE small v1.5 model through FastEmbed. A **dense vector** represents the chunk with a fixed-length array of real-valued coordinates. The model returns 384 coordinates per text. Store the vector with its exact chunk identity and embedding configuration, including any input convention that changes the result. The body and source locator can stay in a separate passage store. At query time, embed the question with the paired query encoder or query method for that same space, using the same documented configuration. A newly embedded question can search already indexed passages without recomputing their vectors.

Guide's trial index assigns one vector row each to `E42`, `C42`, and `W9`. Row two in Python's zero-based indexing belongs to `W9` because the ID sequence and vector sequence were produced in the same order. A batched embed response must preserve that mapping. If an input fails or responses arrive out of order, use the API's returned indices or explicit input identities before upserting. Misaligned IDs can produce an apparently good score with the wrong citation. Model dimensions, tokenizer and pooling behavior, and any query or passage instructions all belong to the configuration. **Pooling** is the operation that turns multiple token-level representations into the one vector used for this match. Use the model's expected pooling and task conventions, then test them on the questions that matter to your application.

## 8.2.3.2 Make the search metric agree with the stored vectors

Cosine similarity compares vector direction after division by the two lengths. Normalize each vector to length one once, then use a dot product to compare them. For the query and documents here, `documents @ query` multiplies each document row by the query vector and sums coordinate products. It yields three scores, in row order. Keeping `axis=1` when computing length matters. It tells NumPy to compute one norm per row. `keepdims=True` leaves the norms shaped as a column, so division scales each row by its own norm.

```python
norms = np.linalg.norm(matrix, axis=1, keepdims=True)
return matrix / norms
```

For two unit vectors `u` and `v`, their squared Euclidean distance is `||u-v||² = 2 - 2(u·v)`. Expanding the squared distance gives two squared norms of one and subtracts twice the dot product. Thus ranking by highest cosine or least Euclidean distance gives the same order for these normalized vectors, apart from ties and numerical effects. A raw dot product on unnormalized vectors can favor a large norm. The storage metric should match the model and its intended use. Also check the direction in an API. One interface may return a similarity to sort descending, another a distance to sort ascending.

The application still decides eligibility. The exercise's ranked list filters source IDs before returning candidates. It computes on a tiny trusted numerical fixture where all vectors are locally available. In production, apply tenant and applicable authorization filters before exposing scores, text, or candidates to the rest of the workflow. Recheck sensitive scope at materialization as required by [6.10.5](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5). A cutoff like `0.70` is a policy for an evaluated workload, not a universal signal that a passage supports the answer. If two sentences discuss Saturday but give different approvers, their high similarity may reveal only that both are about the right subject.

## 8.2.3.3 Run local inference and verify ranking

In a Python 3.13 virtual environment install `fastembed==0.7.4`. Its dependencies supply NumPy and the ONNX inference runtime. The first call loads public model artifacts from the FastEmbed cache or downloads them. Embedding the fixture happens on local CPU. The script checks the dimensions, rejects unusable norms, and pairs the scores with IDs using `zip(..., strict=True)`. It computes an **exact search** over all three rows, meaning it scores every supplied vector directly.

```sh
python -m pip install 'fastembed==0.7.4'
python code/8.2.3/search_embeddings.py
```

Runnable file [search_embeddings.py](code/8.2.3/search_embeddings.py).

```python file=search_embeddings.py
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
```

The CPU run with the named model produced `W9` at about `0.6957`, `C42` at `0.6160`, and `E42` at `0.5794`. The score of the useful `W9` passage illustrates why a guessed cutoff of `0.70` would fail even this case. The restricted result contains only `C42` and `E42`. That query cannot get the approval fact from the returned evidence, even though the other passages share vocabulary about badges. These scores describe one model and fixture. Selecting a model needs a representative set of labeled retrieval requests, tests for scope and language differences, and direct measurements of indexing and serving capacity.

## 8.2.3.4 Try it when a model change keeps the same dimension

Guide changes only its query encoder. The new model also emits 384 coordinates, and the dot product runs. What comparison should the team make before it routes traffic to that index?

**Worked answer.** Build a version of the passage index with the compatible encoder and settings, and compare both matched query-index pairs on the same labeled questions. Include exact-ID lookups and paraphrases. Recheck permissions and compare the supporting source IDs. Give each active version its own routing identity, so Guide can switch query and index together. As the collection grows, the storage system that holds those versions becomes part of the retrieval contract.

## Sources

- Documents the local embedding runtime and retrieval embedding interface used in the example. [FastEmbed 0.7.4](https://pypi.org/project/fastembed/0.7.4/)
- The model card describes its retrieval use, query conventions, and embedding space. [BAAI BGE small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5)
- Reimers and Gurevych, 2019. Describes independent sentence representations trained for comparison by cosine similarity. [Sentence-BERT](https://arxiv.org/abs/1908.10084)

Verified on: 2026-12-28
