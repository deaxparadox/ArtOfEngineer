<a id="topic-8-9-1"></a>
# 8.9.1 Vectors, tensors, dot products, and norms

Guide must compare two questions with three passages. A developer gets a single number for each question and assumes the retrieval scores are ready. A question needs three scores here, one per passage. Before investigating relevance, make it possible to point to a particular score and say which question and passage produced it.

## 8.9.1.1 Give each axis a meaning

A **scalar** is one number. A **vector** is an ordered list of numbers. A **matrix** arranges numbers in rows and columns. In model code, a **tensor** is an array with one or more axes, or a scalar with zero axes. Its **shape** records each axis length. A `(3, 3)` array can contain three passages with three features each. A second array with exactly the same shape could contain something entirely different. The feature ordering and row identities are part of the contract.

Guide uses hand-assigned vectors here to make each operation visible. The first passage is `W10 = [3, 4, 0]`, the second is `W9 = [8, 6, 0]`, and the third is `C42 = [0, 1, 2]`. The question vectors are `[1, 1, 0]` and `[0, 0, 1]`. The coordinates stand in for a common representation. [8.2.3](QA-8.2.3-embeddings-and-cosine-similarity.md#topic-8-2-3) produces learned coordinates with a model.

For one question and passage, the **dot product** multiplies corresponding coordinates and sums. For the first question and `W10` it is `1×3 + 1×4 + 0×0 = 7`. For the same question and `W9` it is `14`. The **Euclidean norm** measures a vector's length. It is the square root of the sum of squared coordinates, so `W10` has length five and `W9` length ten. Under cosine similarity, these two pairs tie because `7/(sqrt(2)×5) = 14/(sqrt(2)×10)`. Dot product rewards magnitude as well as alignment. The [embedding lesson in 8.1.4](QA-8.1.4-embeddings.md#topic-8-1-4) explores when to normalize. Date eligibility still decides whether an archived passage should participate at all.

## 8.9.1.2 Keep the axes you need in the result

Put the questions in a `(2, 3)` matrix. Transpose the passage matrix so each column is one passage. Matrix multiplication reduces the shared feature axis and keeps the question and passage axes.

```text
queries @ passages.T -> scores
(q, d)  @ (d, p)     -> (q, p)
Q0 scores -> W10, W9, C42
Q1 scores -> W10, W9, C42
```

`d` is the feature count. It must agree on both sides. A batch is an outer axis collecting independent inputs. Stacking two sets of questions creates shape `(2, 2, 3)`, with meanings batch, question, and feature. Multiplying by the same passage matrix yields `(2, 2, 3)) again, now with meanings batch, question, and passage. A matching size of three hides the change in meaning. NumPy applies the two-dimensional multiplication over the leading batch axes. This is a form of **broadcasting**, applying a compatible operation across axes without explicitly copying the input for each case.

```python
result = queries @ passages.T
lengths = np.linalg.norm(passages, axis=1)
```

`axis=1` asks for one length per passage row. Omitting it on this matrix would compute a norm for the whole input under NumPy's default and lose the individual lengths. Run `python code/8.9.1/score_passages.py` with Python 3.13 and `numpy==2.3.5`. [score_passages.py](code/8.9.1/score_passages.py)

```python file=score_passages.py
"""Inspect shapes and score synthetic Guide passages with NumPy."""

import numpy as np


def score(queries, passages):
    if queries.ndim < 2 or passages.ndim != 2:
        raise ValueError("expected query vectors in rows and a passage matrix")
    if queries.shape[-1] != passages.shape[-1]:
        raise ValueError("queries and passages must share a feature space")
    return queries @ passages.T


def main():
    passages = np.array([[3, 4, 0], [8, 6, 0], [0, 1, 2]], dtype=np.float64)
    queries = np.array([[1, 1, 0], [0, 0, 1]], dtype=np.float64)
    result = score(queries, passages)
    np.testing.assert_array_equal(result, [[7, 14, 1], [0, 0, 2]])
    lengths = np.linalg.norm(passages, axis=1)
    np.testing.assert_allclose(lengths, [5, 10, np.sqrt(5)])

    batches = np.stack((queries, 2 * queries))
    batched = score(batches, passages)
    assert batched.shape == (2, 2, 3)
    np.testing.assert_array_equal(batched[1], 2 * result)
    print("Scores:", result.tolist())
    print("Passage lengths:", lengths.round(4).tolist())
    print("Batched input and output:", batches.shape, batched.shape)


if __name__ == "__main__":
    main()
```

The first row was `[7, 14, 1]`, and the second was `[0, 0, 2]`. Doubling the second batch's queries doubled its dot products. If the matrix had instead been transposed at the wrong boundary, this square passage fixture could still produce a plausible shape. The numeric and row-identity checks are what distinguish the intended operation.

## 8.9.1.3 Try it when scores appear grouped incorrectly

A batch now contains two sessions, each with two questions. How do you find the score of the second question in the first session for `C42`?

**Worked answer.** The output order is batch, question, passage, so use `scores[0, 1, 2]` with the stated row order. The score is `2` in the fixture. Knowing why that score is assigned to `C42` still leaves a question for the application. How often does a signal predict that the caller needs a particular source?

## Sources

- Defines matrix multiplication over the last two dimensions and broadcasting of leading dimensions. [NumPy 2.3, matmul](https://numpy.org/doc/2.3/reference/generated/numpy.matmul.html)
- Defines norms and their axis behavior. [NumPy 2.3, linalg.norm](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.norm.html)

Verified on: 2026-12-29
