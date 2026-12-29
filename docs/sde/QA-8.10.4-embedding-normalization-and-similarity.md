<a id="topic-8-10-4"></a>
# 8.10.4 Embedding normalization and similarity choice

Guide’s new dense store puts the Site A map ahead of W10 on the approver query. The migration copied the same vectors but changed the score from cosine to raw inner product. A two-coordinate stand-in makes the change visible. Use query `(1, 0)`, W10 `(1, 0)`, and MAP `(3, 4)`. These are hand-picked vectors for arithmetic.

## 8.10.4.1 Follow the magnitude through the score

The dot product adds pairwise coordinate products. Here it reads the first coordinate, so MAP scores 3 and W10 scores 1. Scale MAP by two and the raw score doubles. Its direction stays the same.

**L2 normalization** divides every coordinate by the vector’s Euclidean length, the square root of the sum of squared coordinates. MAP’s length is five, so its normalized vector is `(0.6, 0.8)`. W10 and the query already have length one. The normalized dot product is the cosine similarity taught in [8.9.14 Implement cosine similarity and a small attention example](QA-8.9.14-implement-cosine-and-attention.md#topic-8-9-14). W10 now scores 1 and MAP scores 0.6.

Euclidean distance, also called **L2 distance**, measures the length of the difference between two vectors. On normalized vectors, expanding the square gives `||q - v||² = ||q||² + ||v||² - 2(q·v) = 2 - 2(q·v)`. Thus the ranking by smallest squared distance agrees with the ranking by largest cosine. W10’s distance squared is zero. For MAP it is `0.4² + 0.8² = 0.8`. Small floating-point differences near a tie can still change boundary results.

## 8.10.4.2 Check the transformation with both score conventions

The executable [compare_vector_metrics.py](code/8.10.4/compare_vector_metrics.py) uses Python 3.13. The `hypot(*vector)` call passes each coordinate as an argument and computes Euclidean length. The zero check happens before division because a zero vector has no direction. The scorer uses `sumprod` to add coordinate products and `dist` to compute Euclidean distance.

```python
unit_query = unit(query)
unit_vector = unit(vector)
cosine[passage_id] = sumprod(unit_query, unit_vector)
squared_l2[passage_id] = dist(unit_query, unit_vector) ** 2
```

Watch MAP move through the loop. Its raw dot is 3. Its unit vector is `(0.6, 0.8)`. The cosine assignment records 0.6, and the distance assignment records about 0.8. The assertion checks the algebraic relationship for both passages.

```python file=compare_vector_metrics.py
from math import dist, hypot, isclose, sumprod


def unit(vector):
    length = hypot(*vector)
    if length == 0:
        raise ValueError("zero vector has no direction")
    return tuple(value / length for value in vector)


def main():
    query = (1.0, 0.0)
    passages = {"W10": (1.0, 0.0), "MAP": (3.0, 4.0)}

    unit_query = unit(query)
    raw_dot, cosine, squared_l2 = {}, {}, {}
    for passage_id, vector in passages.items():
        unit_vector = unit(vector)
        raw_dot[passage_id] = sumprod(query, vector)
        cosine[passage_id] = sumprod(unit_query, unit_vector)
        squared_l2[passage_id] = dist(unit_query, unit_vector) ** 2
        assert isclose(squared_l2[passage_id], 2 - 2 * cosine[passage_id])

    assert max(raw_dot, key=raw_dot.get) == "MAP"
    assert max(cosine, key=cosine.get) == "W10"
    assert min(squared_l2, key=squared_l2.get) == "W10"
    for label, scores in (
        ("raw dot", raw_dot), ("cosine", cosine), ("unit squared L2", squared_l2),
    ):
        print(label, {key: round(value, 3) for key, value in scores.items()})

    try:
        unit((0.0, 0.0))
    except ValueError as error:
        print(error)
    else:
        raise AssertionError("zero vector was accepted")


if __name__ == "__main__":
    main()
```

The run selected MAP with raw dot and W10 with either normalized metric. Use the embedding model’s intended score and validate it on representative judgments. Some models are trained for raw inner product, where vector magnitudes can affect ranking. If you move from cosine to a normalized inner-product implementation, normalize at insertion and query time and compare equivalent thresholds. For instance, a cosine of at least 0.8 corresponds to squared L2 at most 0.4 for unit vectors. Faiss `METRIC_L2` reports squared L2, while a serving API can use a different convention.

## 8.10.4.3 Try normalizing on just one side

Normalize only the query above and leave MAP at `(3, 4)`. Does the score become cosine? What if only the documents are normalized and the query is `(2, 0)`?

**Worked answer.** In the first case the raw dot scores are still 3 and 1. In the second case the scores are 1.2 and 2, preserving cosine order for this nonzero query because every document score is multiplied by the same query length. The scores themselves are scaled, so a threshold calibrated in cosine units cannot be copied. Once Guide fixes the scoring contract, it can ask whether it needs to score every eligible vector on every request.

## Sources

- Faiss documents inner product, squared L2, and the normalized cosine mapping. [MetricType and distances](https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances)
- Python 3.13 documents the arithmetic helpers used in the lab. [math functions](https://docs.python.org/3.13/library/math.html)

Verified on: 2026-12-29
