<a id="topic-8-10-1"></a>
# 8.10.1 Lexical retrieval and BM25 vs dense retrieval

Two people ask Guide about Site A. One types “C42 badge.” The other types “weekend signoff,” looking for the Saturday approver. A search that ignores exact identifiers may substitute E42, whose temporary employee badge lasts thirty days. A search that requires shared words may never find W10, which says “Saturday entry approval.” Both users have given Guide useful evidence. The search engine has to know what kind of evidence each user supplied.

## 8.10.1.1 Ask which passages contain the term

A lexical retriever compares the terms in the query with the terms in the indexed text. An **analyzer** decides what counts as a term. Here it lowercases text and keeps runs of ASCII letters and digits. So `C42` becomes the single term `c42`. On a real identifier field, check what happens to punctuation in codes such as `C-42` and keep a dedicated exact field when the original spelling carries meaning.

Guide could tokenize every passage at query time and count the matches. It can move that work to ingestion. An **inverted index** goes from a term to a list of passages containing it, called a **postings list**. Each entry can store the number of occurrences. The query asks for just two lists.

```text
c42   -> C42 once
badge -> C42 once, E42 once
```

Counting matching terms puts C42 first here. Now suppose longer badge manuals repeat “badge” throughout. A repeated common word can swamp a single, decisive code if every repetition earns full credit.

## 8.10.1.2 Work out what one more occurrence should buy

BM25 is a lexical ranking formula. It gives a rarer term more weight, lets repeated occurrences contribute with diminishing returns, and adjusts how strongly length affects that contribution. In this lab, `N` is the number of passages and `df` is the number containing the term. The rarity weight, called **inverse document frequency**, is `ln(1 + (N - df + 0.5)/(df + 0.5))`. With three passages, `c42` appears in one and gets about 0.981. `badge` appears in two and gets about 0.470.

The remaining decision concerns the individual passage. Let `f` be its term count and `L` its length divided by average passage length. For each matching term, multiply the rarity weight by the following factor.

```text
(k1 + 1) * f / (f + k1 * (1 - b + b * L))
```

For an average-length passage, `L` is 1. With `k1 = 1.2`, the first occurrence earns a factor of 1, the second takes it to 1.375, and a hundred take it to about 2.174. The denominator grows with the numerator and the gain slows down. The parameter `k1` controls that saturation. The parameter `b` controls the length correction. At `b = 0` length drops out. At `b = 0.75`, C42’s eight terms give it a slight lift compared with passages of nine and eleven terms.

## 8.10.1.3 Build and query the postings

The first loop records passage lengths and counts. In the query loop, the following excerpt takes the number of keys in one postings dictionary as `df`; repeated occurrences inside one passage change the stored value and leave that key count alone.

```python
matches = postings.get(term, {})
df = len(matches)
idf = log1p((count - df + 0.5) / (df + 0.5))
```

The inner loop visits only matching passages and accumulates each weighted contribution. Sorting by the negative score puts the largest first and passage ID breaks ties. The executable [rank_policy_terms.py](code/8.10.1/rank_policy_terms.py) uses Python 3.13 and the standard library. This single-field implementation uses positive, smoothed rarity weights and counts each distinct query term once. Its scoring is a teaching variant, with simplified analysis and no search engine field statistics or query boosts.

```python file=rank_policy_terms.py
from collections import defaultdict
from math import log1p
import re


def terms(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def bm25(passages, query, k1=1.2, b=0.75):
    postings = defaultdict(dict)
    lengths = {}
    for passage_id, body in passages.items():
        tokens = terms(body)
        lengths[passage_id] = len(tokens)
        for term in tokens:
            counts = postings[term]
            counts[passage_id] = counts.get(passage_id, 0) + 1

    if not sum(lengths.values()):
        return []
    count = len(lengths)
    mean_length = sum(lengths.values()) / count
    scores = defaultdict(float)
    for term in sorted(set(terms(query))):
        matches = postings.get(term, {})
        df = len(matches)
        idf = log1p((count - df + 0.5) / (df + 0.5))
        for passage_id, frequency in matches.items():
            scaled_length = 1 - b + b * lengths[passage_id] / mean_length
            weight = (k1 + 1) * frequency / (frequency + k1 * scaled_length)
            scores[passage_id] += idf * weight
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def main():
    passages = {
        "C42": "C42 contractor badge expires seven days from issuance",
        "E42": "E42 temporary employee badge expires thirty days from issuance",
        "W10": "Site A Saturday entry approval goes to the site access manager",
    }
    badge = bm25(passages, "C42 badge")
    assert [passage_id for passage_id, _ in badge] == ["C42", "E42"]
    assert bm25(passages, "weekend signoff") == []
    assert bm25({"empty": ""}, "C42") == []
    print([(passage_id, round(score, 3)) for passage_id, score in badge])
    print("weekend signoff:", bm25(passages, "weekend signoff"))


if __name__ == "__main__":
    main()
```

Running it gave C42 1.541 and E42 0.477. “Weekend signoff” returned an empty list. Both query terms have empty postings under our analyzer, so the code reaches the final sort with no scores.

Dense retrieval compares embeddings, vectors learned to put related inputs near one another. A dense model can give “weekend signoff” and “Saturday entry approval” a strong score even with no shared term. Whether it does depends on the model and corpus. Dense scores can also put C42 and E42 close because almost every word in their descriptions concerns badges. The exact-code field can enforce an explicit code while dense retrieval handles open wording. See [8.2.3 Embeddings and cosine similarity](QA-8.2.3-embeddings-and-cosine-similarity.md#topic-8-2-3).

## 8.10.1.4 Try a repeated keyword

Add another occurrence of `badge` to E42. Which statistics change? Can that alone give W10 a score?

**Worked answer.** The passage grows and E42’s count for `badge` rises from one to two. The mean length also rises. The document frequency of `badge` stays two, and the document frequency of `c42` stays one. W10 still shares no terms with this query. A query can be rich in meaning and leave a lexical index with nothing to score. When the two retrievers do find candidates, Guide needs a rule for combining their votes.

## Sources

- Robertson and Zaragoza, 2009. Section 3.4 develops the BM25 term-frequency and length terms. [The Probabilistic Relevance Framework](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf)
- Lucene 9.12.1 documents the positive inverse document frequency formula and parameter meanings. [BM25Similarity](https://lucene.apache.org/core/9_12_1/core/org/apache/lucene/search/similarities/BM25Similarity.html)
- Sentence Transformers explains the difference between lexical matches and independently computed dense embeddings. [Retrieve & Re-Rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)

Verified on: 2026-12-29
