<a id="topic-8-1-4"></a>
# 8.1.4 Embeddings

The contractor asks, “Who clears me to come in this weekend?” Guide's policy says, “The shift supervisor approves Saturday access.” A lookup that requires shared words can miss the right excerpt. A lookup that accepts any broadly related passage can find instructions from a different site. Guide needs a way to rank likely matches while preserving the policy boundaries that make one answer applicable.

## 8.1.4.1 Give a question and a passage comparable representations

An **embedding** is a learned numerical representation. Here it means a **vector**, an ordered list of coordinates, used to summarize a piece of text for similarity search. An embedding model processes the question and gives Guide one vector. It does the same for each passage, usually ahead of time. Depending on the embedding model, questions and documents can use the same encoding procedure or intentionally different ones that still produce aligned coordinates. Two vectors belong to the same **embedding space** when their coordinates are comparable under the model's contract.

This is a different representation from the token lookup in [8.1.1](QA-8.1.1-tokens.md#topic-8-1-1). The lookup gives the language model an input vector for each token ID. A text embedding represents a question or passage as a unit for a comparison task. It comes from an encoder trained to organize examples in a useful space. Comparing vectors from passages lets Guide find related formulations even when the words differ. How well it works depends on the model's training, the text unit chosen, and the kind of similarity the application needs.

In practice, store each passage embedding with its source and revision, the embedding model or index version, and authoritative permission data or a link to it. A model change can alter the coordinates even if the vectors have the same number of dimensions. Guide can build a new compatible index and switch queries and documents together after checking retrieval quality. Simply mixing vectors that happen to have the same length breaks the meaning of their comparison.

## 8.1.4.2 Compare directions on the whiteboard

Use tiny hand-assigned vectors for Guide's question and two passages. The coordinates are illustrative. Real embedding dimensions usually lack a simple label such as “approval” or “weekend.” The query vector is `(3, 1, 0)`, `W9` is `(2, 1, 0)`, and `C42` is `(1, 0, 3)`. Start with a **dot product**, the sum of the products of corresponding coordinates. The query and `W9` yield `3×2 + 1×1 + 0×0 = 7`. Raising the scale of one vector also raises the raw dot product when their alignment is positive.

To compare direction, divide by the product of their lengths. A vector's length, its Euclidean **norm**, is the square root of the sum of its squared coordinates. The result is **cosine similarity**. The query and `W9` give `7 / (√10 × √5)`, approximately `0.9899`. For `C42` the dot product is `3` and the two norms are both `√10`, so its score is `0.30`. If vectors have already been normalized to length one, the dot product gives the cosine directly. A vector of length zero needs separate handling because it has no direction for this calculation.

Now add another site's excerpt at `(6, 2, 0)`. It has the same direction as the query, so its cosine is `1`. That is a stronger numerical match than `W9`. Guide still needs Site A's policy. Determine which passage IDs can be considered for the current caller, site, task, and time. Then use similarity to rank those candidates. Exact policy IDs, versions, and scope remain separate data with their own checks. The score measures directional similarity in this space. It gives neither a probability of correctness nor an authorization decision.

## 8.1.4.3 Run the smallest useful retrieval example

The core computation multiplies pairs of coordinates, then divides by the product of their norms. `zip(..., strict=True)` raises when dimensions differ. `hypot(*left)` passes the coordinates to the standard-library function that computes their Euclidean norm. In `rank`, the trusted `allowed_sources` set determines eligibility before the code computes any score. Watch the extra site's excerpt skip the loop's scoring path even though its hypothetical score would be highest.

```python
numerator = sum(a * b for a, b in zip(left, right, strict=True))
denominator = hypot(*left) * hypot(*right)
```

Run `python code/8.1.4/rank_embeddings.py` with Python 3.13. The script compares a few known vectors exactly and uses `isclose` for floating-point checks. It uses an explicit `space` label to guard a same-dimension model mismatch. No embedding model, index service, or passage authorization service runs in this fixture. [rank_embeddings.py](code/8.1.4/rank_embeddings.py)

```python file=rank_embeddings.py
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
```

The local run ranked `W9` at `0.9899` and `C42` at `0.3000` for the approver question. A two-part question about badge lifetime and approval now exposes a retrieval problem. The higher score answers the approver subquestion. A limit of one excerpt may still omit the badge duration. Check coverage of the required evidence with the case-specific measures in [6.6.2](QA-6.6.2-retrieval-metrics.md#topic-6-6-2), and use known exact references where the task supplies them. The next retrieval section will examine indexing and hybrid search in more depth.

## 8.1.4.4 Try it after changing embedding models

Guide switches query embeddings to a new model with the same vector length and still gets high scores from the old passage index. Is equal vector length enough to trust the results?

**Worked answer.** Equal length lets the arithmetic run. Meaningful scores require aligned coordinates. Use compatible query and passage representations, build or refresh the passage index for the new model, and compare retrieval on the same reviewed questions and permission cases. Even when retrieval finds the correct policy, Guide still has to generate an answer that follows it.

## Sources

- [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084). Reimers and Gurevych, 2019. Describes learning sentence vectors useful for semantic comparison with cosine similarity.
- [Vector embeddings](https://developers.openai.com/api/docs/guides/embeddings). Describes text embeddings, search uses, and the relationship between cosine and dot product for normalized vectors.

Verified on: 2026-12-28
