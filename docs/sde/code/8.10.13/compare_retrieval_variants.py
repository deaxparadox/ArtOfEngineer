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
