from collections import defaultdict
from fractions import Fraction


def reciprocal_rank_fusion(rankings, rank_offset=60):
    if rank_offset < 0:
        raise ValueError("rank offset must be nonnegative")
    scores = defaultdict(Fraction)
    for ranking in rankings:
        unique_ids = dict.fromkeys(ranking)
        for rank, passage_id in enumerate(unique_ids, start=1):
            scores[passage_id] += Fraction(1, rank_offset + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def main():
    lexical = ["C42", "W10", "MAP"]
    dense = ["W10", "E42"]
    combined = reciprocal_rank_fusion([lexical, dense])
    assert [passage_id for passage_id, _ in combined] == [
        "W10", "C42", "E42", "MAP",
    ]
    assert dict(combined)["W10"] == Fraction(1, 61) + Fraction(1, 62)
    assert reciprocal_rank_fusion([["C42", "C42", "W10"]]) == [
        ("C42", Fraction(1, 61)), ("W10", Fraction(1, 62)),
    ]
    print([(passage_id, round(float(score), 6)) for passage_id, score in combined])
    print("no dense result:", [key for key, _ in reciprocal_rank_fusion([lexical, []])])


if __name__ == "__main__":
    main()
