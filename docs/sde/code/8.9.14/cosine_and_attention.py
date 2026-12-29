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
