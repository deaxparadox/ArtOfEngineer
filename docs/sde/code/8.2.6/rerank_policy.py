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
