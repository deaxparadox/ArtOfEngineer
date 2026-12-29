<a id="topic-8-10-2"></a>
# 8.10.2 Hybrid fusion

A Site A worker asks “Who signs off on Saturday entry for someone with a C42 badge?” The lexical list starts with C42 because the identifier is specific. The dense list starts with W10 because it expresses the approval relationship. Guide needs the instructions for the approver and may also want the badge rule nearby.

## 8.10.2.1 Compare positions when scores have different units

The shortlist in [8.2.5 Hybrid search](QA-8.2.5-hybrid-search.md#topic-8-2-5) combines two ways of finding a passage. Suppose the lexical score of C42 is 5.4 and the dense cosine score of W10 is 0.82. Adding the raw scores makes a point of lexical score carry the same weight as a point of cosine similarity. The first score depends on term statistics and query construction. The second depends on vector geometry. The units give no reason to equate a point of each.

**Reciprocal rank fusion**, or **RRF**, discards the scores and uses a passage's position in each list. With one-based rank `r`, a list contributes `1 / (c + r)`, where `c` is a nonnegative **rank offset**. A missing passage contributes zero from that list. A small offset gives first place a much larger advantage over second place. With a larger offset the two contributions are closer in size. The original paper used 60, which is the starting value in this example.

| Passage | Lexical rank | Dense rank | Fused score with c = 60 |
| --- | ---: | ---: | ---: |
| W10 | 2 | 1 | 0.032522 |
| C42 | 1 | — | 0.016393 |
| E42 | — | 2 | 0.016129 |
| MAP | 3 | — | 0.015873 |

W10 accumulates `1/62 + 1/61`, and C42 survives on one vote. Presenting the fused list as a confidence probability would lose the reason the number has that size. Adding a second near-identical retrieval branch can give redundant votes to every passage it returns.

## 8.10.2.2 Merge once per passage per list

The following excerpt normalizes each retriever's contribution to one vote per passage ID. A dictionary created with `dict.fromkeys` retains the first occurrence order. Enumerating from one assigns ranks after that deduplication. If a source produces C42 twice, this policy makes the following W10 rank two.

```python
unique_ids = dict.fromkeys(ranking)
for rank, passage_id in enumerate(unique_ids, start=1):
    scores[passage_id] += Fraction(1, rank_offset + rank)
```

The runnable [fuse_policy_ranks.py](code/8.10.2/fuse_policy_ranks.py) uses Python 3.13 and exact rational arithmetic to make ties visible. Its secondary sort by ID puts C42 before E42 if they receive exactly the same score. In Guide the join key would include tenant and revision information, and both branches would already be scoped to eligible evidence.

```python file=fuse_policy_ranks.py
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
```

The run returned `W10, C42, E42, MAP`. With an empty dense list it returned `C42, W10, MAP`. In production, record whether an empty branch found zero candidates or timed out. They have the same mathematical contribution and different operational meanings.

RRF is convenient when score scales vary. It also discards the gap between ranks one and two. When a score gap consistently carries useful evidence on held-out queries, a calibrated weighted score is worth testing. Start with fixed list depths and compare under the same downstream evidence budget. A branch that retrieves one candidate gets fewer chances to vote than a branch returning fifty, and a passage omitted by both branches stays omitted.

## 8.10.2.3 Try shortening a branch

Return only C42 from the lexical branch and `W10, E42` from the dense branch. Why does W10 lose the lead it had above?

**Worked answer.** W10 loses its (1/62) vote from lexical search. W10 and C42 each retain a first-place vote of (1/61), so the stated tie rule puts C42 first. Depth is a ranking decision even before fusion begins. The next question is whether Guide can inspect the query and each survivor more closely before spending the final context budget.

## Sources

- Cormack, Clarke, and Büttcher, 2009. Defines RRF, its rank offset, and the experiments that used 60. [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)
- Elasticsearch documents rank windows and rank constants in its implementation. [Reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)

Verified on: 2026-12-29
