"""Compare a lexical rule with a fitted badge-request baseline."""

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import make_pipeline


TRAIN = (
    ("is my badge active", 1),
    ("when does my badge expire", 1),
    ("check expiry for my visit", 1),
    ("look up my pass status", 1),
    ("will my badge work on Saturday", 1),
    ("is badge B17 still valid", 1),
    ("show my current badge expiry", 1),
    ("how long do contractor badges last", 0),
    ("what is the badge validity policy", 0),
    ("explain the badge rules for contractors", 0),
    ("who approves weekend access", 0),
    ("where is the general expiry rule", 0),
    ("how do contractors apply for a badge", 0),
    ("show the Site A policy", 0),
)

TEST = (
    ("ordinary live request", "is my badge active this morning", 1),
    ("wording shift", "can I still get through the gate", 1),
    ("different identifier", "is badge Q77 still valid", 1),
    ("policy language", "what is the general badge expiry policy", 0),
    ("misleading phrase", "which policy explains my badge", 0),
    ("ordinary policy request", "who approves Saturday access", 0),
)


def main():
    train_text, train_labels = zip(*TRAIN)
    categories, test_text, expected = zip(*TEST)
    rule = [int("my badge" in text or "my pass" in text) for text in test_text]

    model = make_pipeline(
        CountVectorizer(ngram_range=(1, 2)),
        LogisticRegression(max_iter=1000),
    )
    model.fit(train_text, train_labels)
    predictions = model.predict(test_text).tolist()

    for name, labels, expected_counts in (
        ("phrase rule", rule, [[2, 1], [2, 1]]),
        ("logistic", predictions, [[2, 1], [1, 2]]),
    ):
        counts = confusion_matrix(expected, labels, labels=[0, 1]).tolist()
        assert counts == expected_counts
        print(name, counts)
        for category, actual, prediction in zip(categories, expected, labels, strict=True):
            if actual != prediction:
                print(f"  {category}: expected {actual}, got {prediction}")


if __name__ == "__main__":
    main()
