<a id="topic-8-2-6"></a>
# 8.2.6 Reranking

Guide's first search for “Who can approve Saturday access for a contractor at Site A?” gives `C42`, then `E42`, then `W9`. The first two are badge-duration rules. A larger context could include all three, but the only passage that answers this question is `W9`. Guide has found the evidence and needs to move it up before selecting what the generator receives.

## 8.2.6.1 Spend the expensive comparison on a shortlist

**Reranking** scores or reorders candidates returned by an earlier search. Vector retrieval can use a **bi-encoder**, which encodes question and passage independently in compatible spaces. That independence lets Guide store document vectors ahead of time and compare one query vector to many passages. It also means the query and document are summarized before they interact. A **cross-encoder** takes a question and passage together as one input and produces a relevance score for that pair. It can pay attention to how words in the question interact with details in the passage. The pair-specific computation is done for this query, so reuse of precomputed document vectors cannot remove that work.

Guide runs the cross-encoder over a bounded shortlist after retrieval and authorization. Sending every document to the cross-encoder would grow work with the size of the corpus. Instead decide how many candidates must be passed to preserve evidence, how many pairs can be scored within the request budget, and how much text the final context can include. Batching pairs can improve throughput, and candidate count and passage length still affect work. A cross-encoder accepts only a limited amount of text per pair. Check which content is lost if it truncates a long passage, particularly the scope or exception that determines whether the document applies.

There are three separate cuts. The first retrieval list might miss `W9` altogether. A cap imposed **before** reranking might discard it even if it appeared third. A cap imposed **after** reranking might keep `W9` for a one-fact question and exclude another required passage on a two-fact one. Compare input candidates, reranked IDs, and the final context on the same trace. The reranker is evidence for improved ordering within its candidates. For a combined question, context selection can still require complementary facts and remove redundant overlaps. See [6.7.6](QA-6.7.6-context-trimming-and-reranking.md#topic-6-7-6).

## 8.2.6.2 Watch the same model rerank two different shortlists

The fixture supplies the order `C42, E42, W9` from a prepared first stage. All three passages are eligible for the fixture caller to read. `E42` can be read and still represent the wrong role for this question. The local FastEmbed model computes a score for each `(question, passage)` pair. Pair scores with the original IDs before sorting. This snippet is the point at which a lower-ranked input can move up, provided it reached `shortlist` in the first place.

```python
passages = [text for _, text in shortlist]
scores = encoder.rerank(question, passages)
ranked = [(source, float(score)) for (source, _), score in zip(shortlist, scores, strict=True)]
return sorted(ranked, key=lambda row: (-row[1], row[0]))
```

Run with Python 3.13 and `fastembed==0.7.4`. This example loads a different model from [8.2.3](QA-8.2.3-embeddings-and-cosine-similarity.md#topic-8-2-3). FastEmbed can download the public ONNX model artifacts on first use, then runs the scoring locally. The `candidate_limit` changes the input before the cross-encoder call. Both runs use the same question, model, and text for each passage they score. [rerank_policy.py](code/8.2.6/rerank_policy.py)

```sh
python -m pip install 'fastembed==0.7.4'
python code/8.2.6/rerank_policy.py
```

```python file=rerank_policy.py
"""Rerank a fixed shortlist with a local FastEmbed cross-encoder."""

from fastembed.rerank.cross_encoder import TextCrossEncoder


MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
QUESTION = "Who can approve Saturday access for a contractor at Site A?"
CANDIDATES = (
    ("C42", "Site A contractor badges last seven days after issuance."),
    ("E42", "Site A temporary employee badges stay valid for thirty days."),
    ("W9", "Site A Saturday access for contractors requires approval from the shift supervisor."),
)


def rerank(encoder, question, candidates, candidate_limit):
    shortlist = candidates[:candidate_limit]
    if not shortlist:
        return []
    passages = [text for _, text in shortlist]
    scores = encoder.rerank(question, passages)
    ranked = [(source, float(score)) for (source, _), score in zip(shortlist, scores, strict=True)]
    return sorted(ranked, key=lambda row: (-row[1], row[0]))


def main():
    encoder = TextCrossEncoder(MODEL, threads=1)
    wide = rerank(encoder, QUESTION, CANDIDATES, candidate_limit=3)
    narrow = rerank(encoder, QUESTION, CANDIDATES, candidate_limit=2)
    assert [source for source, _ in wide] == ["W9", "C42", "E42"]
    assert [source for source, _ in narrow] == ["C42", "E42"]
    for source, score in wide:
        print(f"{source}: {score:.4f}")
    print("With only two input candidates:", [source for source, _ in narrow])


if __name__ == "__main__":
    main()
```

The local run with three candidates put `W9` first at approximately `9.5334`, followed by `C42` at `-2.5951` and `E42` at `-8.5753`. Use these scores to order this query's candidates within the reranker. When the candidate cap is two, the model only reorders `C42` and `E42`. It cannot reach `W9`. This run isolates the candidate cutoff on one synthetic question. Use representative labeled cases and timings to evaluate quality and latency for the full system.

## 8.2.6.3 Try it when retrieval recall rises and latency misses its target

Increasing the input shortlist from 20 to 200 recovers `W9` on more queries, but scoring the extra pairs makes Guide's slowest responses miss their target. What do you compare next?

**Worked answer.** Measure how often the required evidence was present in the first 20, in larger candidate sets, and in the final context. Repeat on realistic filtered slices. Inspect whether a better first-stage query or an exact document reference can retrieve `W9` earlier. Test intermediate shortlist sizes and batching under measured load, and compare reranker latency, useful outcomes, and final coverage. A larger candidate list is one way to give the scorer useful evidence. A clearer retrieval query can help get the right evidence into a smaller list.

## Sources

- Sentence Transformers explains why a bi-encoder retrieves and a cross-encoder scores a smaller set of pairs. [Retrieve & Re-Rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
- Identifies the inference library and model used for the local demonstration. [FastEmbed 0.7.4](https://pypi.org/project/fastembed/0.7.4/), [MiniLM-L-6 cross-encoder artifact](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2)

Verified on: 2026-12-28
