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
