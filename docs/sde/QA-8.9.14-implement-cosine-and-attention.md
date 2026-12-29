<a id="topic-8-9-14"></a>
# 8.9.14 Implement cosine similarity and a small attention example

Guide finds that two policy vectors tie after normalization. In a model runtime test, changing the final token also changes a representation from before that token. One result follows from the geometry. The other can violate causality. Implement both calculations with enough detail to tell which observations should trigger an investigation.

## 8.9.14.1 Normalize and compare one pair

Use the vectors from [8.9.1](QA-8.9.1-vectors-tensors-dot-products-and-norms.md#topic-8-9-1). With query `[1,1,0]`, `W10=[3,4,0]` has dot product seven and `W9=[8,6,0]` has dot product 14. Their lengths are five and ten. Dividing both vectors by their individual Euclidean norms turns the score into a dot product of unit vectors. The shared query length is `sqrt(2)`, so the two products tie at around 0.9899. A hard eligibility filter would still decide which policy applies to a current request.

Python's `hypot(*vector)` computes the Euclidean length from the unpacked coordinates. A zero vector has no angle, so the function rejects it. `zip(..., strict=True)` raises when vector lengths differ, which prevents dropping tail coordinates silently. The exercise assumes finite, modest-magnitude coordinates. In an index pipeline also validate type, finiteness, and compatible embedding configuration before ranking.

```python
def cosine(left, right):
    return dot(unit(left), unit(right))
```

## 8.9.14.2 Keep masking, weighting, and output distinct

The attention part takes already-projected queries, keys, and values from [8.9.11](QA-8.9.11-transformer-attention-and-positional-information.md#topic-8-9-11). At query index one, Python's exclusive slice `keys[:position + 1]` selects positions zero and one. Scale their dot products by `sqrt(width)`. Softmax subtracts the maximum allowed score before exponentiating. This leaves every weight ratio unchanged and makes the largest exponent equal to one. Later positions are never part of the denominator.

```python
visible_keys = keys[:position + 1]
visible_values = values[:position + 1]
scores = [dot(query, key) / sqrt(width) for key in visible_keys]
allowed = softmax(scores)
```

The padded diagnostic row displays a zero weight for disallowed positions. `zip(*visible_values)` groups components by column, which gives exactly one vector of values per output coordinate. Dotting the weights with each value column yields the output. At the second position the weights are about `(0.6698, 0.3302, 0)` and the output is approximately `(1.3395, 0.6605)`. If the final value is changed to `(200,200)`, the first two outputs stay identical. The last query can use the last value and its output changes.

Run `python code/8.9.14/cosine_and_attention.py` with Python 3.13. This is one unbatched head with fixed projections. It exercises raw arithmetic and the causal dependency without training a Transformer. [cosine_and_attention.py](code/8.9.14/cosine_and_attention.py)

```python file=cosine_and_attention.py
"""Compute cosine ranking and one masked attention head."""

from math import exp, fsum, hypot, isclose, sqrt


def unit(vector):
    length = hypot(*vector)
    if length == 0:
        raise ValueError("zero vector has no direction")
    return tuple(value / length for value in vector)


def dot(left, right):
    return fsum(a * b for a, b in zip(left, right, strict=True))


def cosine(left, right):
    return dot(unit(left), unit(right))


def softmax(scores):
    shift = max(scores)
    exponents = [exp(score - shift) for score in scores]
    total = fsum(exponents)
    return tuple(value / total for value in exponents)


def causal_attention(queries, keys, values):
    if not queries or len(queries) != len(keys) or len(keys) != len(values):
        raise ValueError("queries, keys, and values need the same nonzero length")
    width = len(keys[0])
    if not width or any(len(row) != width for row in (*queries, *keys)):
        raise ValueError("query and key widths must match")
    if not values[0] or any(len(row) != len(values[0]) for row in values):
        raise ValueError("value rows must have the same positive width")

    weights = []
    outputs = []
    for position, query in enumerate(queries):
        visible_keys = keys[:position + 1]
        visible_values = values[:position + 1]
        scores = [dot(query, key) / sqrt(width) for key in visible_keys]
        allowed = softmax(scores)
        weights.append(allowed + (0.0,) * (len(keys) - len(allowed)))
        outputs.append(tuple(dot(allowed, column) for column in zip(*visible_values)))
    return tuple(weights), tuple(outputs)


def main():
    assert isclose(cosine((1, 1, 0), (3, 4, 0)), cosine((1, 1, 0), (8, 6, 0)))
    try:
        cosine((1, 1), (0, 0))
    except ValueError:
        pass
    else:
        raise AssertionError("the zero vector must be rejected")

    queries = ((1, 0), (1, 0), (1, 1))
    keys = ((1, 0), (0, 1), (1, 1))
    values = ((2, 0), (0, 2), (100, 100))
    weights, output = causal_attention(queries, keys, values)
    assert weights[0] == (1.0, 0.0, 0.0) and output[0] == (2.0, 0.0)
    assert isclose(weights[1][0], 0.6697615493266569) and weights[1][2] == 0
    assert all(isclose(sum(row), 1) for row in weights)
    _, revised = causal_attention(queries, keys, (*values[:2], (200, 200)))
    assert revised[:2] == output[:2] and revised[2] != output[2]
    print("Cosine tie at:", round(cosine((1, 1, 0), (3, 4, 0)), 4))
    print("Second position weights:", weights[1])
    print("Second position output:", output[1])


if __name__ == "__main__":
    main()
```

The script checked the cosine tie, rejection of a zero vector, the attention row sums, and invariance of earlier outputs under a future value change. The two calculations start with a dot product but impose different operations. Cosine normalizes each input vector to compare direction. The attention head scales raw scores, normalizes weights across allowed positions, and combines values.

## 8.9.14.3 Try masking after normalization

Suppose the second query includes the third score in softmax and only then zeros its weight. Why does this still alter the output?

**Worked answer.** The third position consumed part of the normalized mass before its weight was zeroed. The weights left over sum to less than one and depend on the future score. Mask before softmax, then test both the row sum and independence from future keys or values. The next lesson uses a tensor library to check how related array operations participate in an actual gradient update.

## Sources

- Vaswani et al., 2017. Defines scaled dot-product attention and masking before softmax. [Attention Is All You Need, §3.2](https://arxiv.org/html/1706.03762v7#S3.SS2)
- Defines the Euclidean vector norm implemented by `hypot`. [Python 3.13, math.hypot](https://docs.python.org/3.13/library/math.html#math.hypot)
- Defines compatible input checks and cosine distance as one minus cosine similarity. [SciPy, scipy.spatial.distance.cosine](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cosine.html)

Verified on: 2026-12-29
