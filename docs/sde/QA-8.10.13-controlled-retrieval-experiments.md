<a id="topic-8-10-13"></a>
# 8.10.13 Compare chunking, query rewriting, top-k, and reranking using controlled experiments

Guide misses the answer to “weekend signoff.” In the next release, the team changes sentence boundaries, adds a rewrite, doubles candidate depth, and turns on reranking. The answer improves. The engineer now has to decide which change to keep if latency rises. One comparison with all four changes cannot tell her which stage found the approval clause or which one put it first.

## 8.10.13.1 Decide what counts as the same evidence

Use a fixed corpus snapshot and query scope. Give each evaluation query a reference to the approved source span, W10’s approval sentence for this question. If the truth set used a particular vector row ID, changing chunk boundaries could make a successful result look like a miss. Instead, label the source span and credit a chunk that includes the evidence. For questions needing two facts, report how often both are present within the final budget. Decide in advance how to handle legitimately unanswerable queries. See [8.9.5 Mathematics for retrieval, training, and evaluation](QA-8.9.5-mathematics-for-retrieval-training-and-evaluation.md#topic-8-9-5).

Use the same final context budget for each comparison. **Candidate top-k** is how many items search supplies to the reranker. **Final depth** is how many the answer stage sees. When chunk sizes change, keeping the same count may increase the number of tokens sent to the model. The toy experiment keeps one final passage, and a production evaluation should enforce a comparable token budget and log what gets truncated.

## 8.10.13.2 Change one thing in each paired contrast

The fixture includes a map, a blank approval form, C42, and W10. A split W10 has a header containing “Site A Saturday entry” and a body with the exact approval sentence. A section-aware W10 keeps them together. The scorer counts distinct shared terms. The rewrite expands one known query to “site a saturday entry approval,” simulating an already-established Site A context. The reranker is a rule that recognizes the phrase “approval goes to.” This purpose-built rule makes the movement visible without using a trained model.

```python
score = len(query_terms & vocabulary(passage.text))
if score:
    ranked.append((score, passage))
```

The original query shares only `weekend` with the map. After rewriting, FORM shares all five terms and MAP shares four. Split W10’s header also shares four and its isolated approval sentence shares two. The tie rule puts MAP before the header, so neither W10 fragment enters the top two. Join the heading and rule and W10 shares all five terms. FORM and W10 now both reach the shortlist. With the deterministic tie break, FORM starts first. The reranker moves W10 to first because W10 contains the approval relation. At candidate depth one, the reranker sees FORM alone.

Run [compare_retrieval_variants.py](code/8.10.13/compare_retrieval_variants.py) with Python 3.13. The `spans` field represents labels attached to the chunks for measurement, and the ranker uses the text alone. A hit means a chunk that covers the relevant source span survived to the final slot.

```python file=compare_retrieval_variants.py
from collections import Counter
from dataclasses import dataclass
import re

HEAD = "Site A Saturday entry"
RULE = "Approval goes to the site access manager."
GOLD_SPAN = "W10:approver"
FINAL_DEPTH = 1


@dataclass(frozen=True)
class Passage:
    key: str
    text: str
    spans: frozenset[str] = frozenset()


def vocabulary(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def corpus(section_chunks):
    passages = [
        Passage("FORM", "Site A Saturday entry approval form provides a blank template."),
        Passage("MAP", "Weekend map for Site A Saturday entry."),
        Passage("C42", "C42 contractor badge expires seven days from issuance."),
    ]
    if section_chunks:
        passages.append(Passage("W10", f"{HEAD}. {RULE}", frozenset({GOLD_SPAN})))
    else:
        passages.append(Passage("W10-heading", HEAD))
        passages.append(Passage("W10-body", RULE, frozenset({GOLD_SPAN})))
    return passages


def run(section_chunks, rewrite, candidate_depth, rerank):
    query = "site a saturday entry approval" if rewrite else "weekend signoff"
    query_terms = vocabulary(query)
    ranked = []
    for passage in corpus(section_chunks):
        score = len(query_terms & vocabulary(passage.text))
        if score:
            ranked.append((score, passage))
    ranked.sort(key=lambda pair: (-pair[0], pair[1].key))
    candidates = [passage for _, passage in ranked[:candidate_depth]]
    if rerank:
        # A transparent proxy for recognizing the approval relation.
        candidates.sort(key=lambda passage: "approval goes to" not in passage.text.lower())

    final = candidates[:FINAL_DEPTH]
    hit = any(GOLD_SPAN in passage.spans for passage in final)
    return [passage.key for passage in candidates], hit


def main():
    variants = {
        "baseline": (False, False, 2, False),
        "rewrite only": (False, True, 2, False),
        "section + rewrite": (True, True, 2, False),
        "section + rewrite + rerank": (True, True, 2, True),
        "same, candidate k=1": (True, True, 1, True),
    }
    hits = []
    for label, settings in variants.items():
        ids, hit = run(*settings)
        hits.append(hit)
        print(label, ids, "final evidence hit:", hit)
    assert hits == [False, False, False, True, False]
    assert Counter(run(True, True, 2, False)[0]) == Counter(run(True, True, 2, True)[0])


if __name__ == "__main__":
    main()
```

| Variant | Candidates before final cutoff, in serving order | Final span hit |
| --- | --- | --- |
| Baseline | MAP | No |
| Rewrite only | FORM, MAP | No |
| Section chunks and rewrite | FORM, W10 | No |
| Section chunks, rewrite, and rerank | W10, FORM | Yes |
| Previous settings with candidate k reduced to one | FORM | No |

The test also checks that the reranker preserves the identity of the two candidates while changing their order. Each neighboring row isolates a setting. The result shows a dependency between retrieving a sufficient candidate set and reranking it. The one query and rule were constructed to expose that dependency.

## 8.10.13.3 Advance from a trace to an evaluation

Freeze judgments and evaluate the same queries against every variant. Use a development set to choose parameters and held-out cases for a final check. Track candidate evidence recall, the rank of the first useful passage, final span coverage, and retrieval/reranking latency and token cost. Count paired wins and losses so a small average improvement cannot hide a broken category. Pick a few categories with different failure mechanisms, then test interactions explicitly. For example, run each of two chunking schemes both with and without rewriting while holding candidate depth and reranker fixed. For reranking, compare candidate depth one and two both with and without the reranker. The gain from reranking can depend on the candidate pool.

## 8.10.13.4 Try a shorter rewrite

Remove “approval” from the rewrite and keep section chunks, depth two, and reranking. Predict the competing scores and run it.

**Worked answer.** FORM, MAP, and W10 all share the four remaining terms. The tie rule selects FORM and MAP, so W10 never reaches reranking. The earlier reranking improvement depends on the candidates created by both the rewrite and the boundaries. Test that interaction across paraphrases and exact identifiers, then check that every reported win uses evidence the caller was allowed to see.

## Sources

- Microsoft describes structural chunk boundaries and context choices. [Chunk documents for vector search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents)
- Ma et al., 2023, study rewriting as a configurable stage before retrieval. [Query Rewriting for Retrieval-Augmented Large Language Models](https://arxiv.org/abs/2305.14283)
- Thakur et al., 2021, compare retrieval architectures across diverse tasks and report the difficulty of transferring results. [BEIR](https://arxiv.org/abs/2104.08663)

Verified on: 2026-12-29
