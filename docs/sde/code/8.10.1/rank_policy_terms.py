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
