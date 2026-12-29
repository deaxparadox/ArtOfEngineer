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
