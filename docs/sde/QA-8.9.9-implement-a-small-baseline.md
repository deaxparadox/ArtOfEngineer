<a id="topic-8-9-9"></a>
# 8.9.9 Implement a small baseline and interpret its failures

Guide has one rule for identifying a request about the caller's actual badge. It looks for “my badge” or “my pass.” The rule cannot pick up “Is badge Q77 still valid?” and sends “Which policy explains my badge?” to the wrong route. A small supervised model earns its place by showing exactly which of those errors it fixes.

## 8.9.9.1 Keep the comparison narrow enough to understand

Use a baseline, meaning a simple reference method against which the new method is measured. Here one path uses the phrase rule and the other uses logistic regression over text counts. Fourteen synthetic labeled questions are available to train the model. Six separate illustrative questions include a different badge identifier, a change of vocabulary, and a general policy question with a misleading possessive phrase. Neither system uses the six answers to fit or select its threshold.

A **bag of words** counts words without keeping their full order. Adding **bigrams**, adjacent word pairs, retains short local patterns such as `still valid` or `general expiry`. `CountVectorizer` fits a vocabulary and turns later text into rows with those count columns. Unseen features do not get new fitted coefficients at prediction time. A pipeline first fits the vocabulary on the training text and then fits the classifier on the encoded rows. It applies the same vocabulary when predicting on the held-out examples.

```python
model = make_pipeline(
    CountVectorizer(ngram_range=(1, 2)),
    LogisticRegression(max_iter=1000),
)
model.fit(train_text, train_labels)
predictions = model.predict(test_text).tolist()
```

The model learns a weighted sum of the available counts and uses the logistic decision from [8.9.8](QA-8.9.8-supervised-learning-and-optimization.md#topic-8-9-8). The library adds regularization by default. The classification is a proposed route. It neither resolves the badge to this caller nor supplies an authorization grant.

## 8.9.9.2 Inspect the disagreements before reporting a winner

The **confusion matrix** groups decisions by actual label (row) and predicted label (column). With labels ordered `[0, 1]`, its first row is true negatives then false positives, and its second row is false negatives then true positives. Based on the program's run, the phrase rule found one of three live lookup cases, and the fitted model found two. Both produced one false positive.

| Held-out case | Phrase rule | Learned baseline |
| --- | --- | --- |
| “Is badge Q77 still valid?” | Missed live lookup | Selected live lookup |
| “Can I still get through the gate?” | Missed live lookup | Missed live lookup |
| “Which policy explains my badge?” | Unnecessary live lookup | Unnecessary live lookup |

The identifier changed from the training examples, but nearby words still supported the correct route. The question about getting through the gate depends on case context or wording the model did not see in useful combinations. If no visit has been selected, Guide may need to clarify the source even when the intended question is about live badge state. The general policy request contains a misleading phrase. Try a relevant trusted feature, such as a selected-visit signal, or add label variations that distinguish actual status from policy explanation. Keep a new test slice to see whether the refinement generalizes after studying these errors.

Run `python code/8.9.9/lexical_router_baseline.py` with Python 3.13 and `scikit-learn==1.8.0`. The data are synthetic and small. This comparison illustrates failure modes rather than estimating production performance. [lexical_router_baseline.py](code/8.9.9/lexical_router_baseline.py)

```python file=lexical_router_baseline.py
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
```

The rule produced `[[2, 1], [2, 1]]`, and the fitted baseline produced `[[2, 1], [1, 2]]`. The fitted model's improvement is one case. Follow [8.9.7](QA-8.9.7-overfitting-and-precision-recall.md#topic-8-9-7) for how to compare error costs and explain why a held-out aggregate alone cannot justify the classifier.

## 8.9.9.3 Try debugging the missed paraphrase

Would adding the held-out phrase “get through the gate” to training prove that the new model handles paraphrases better?

**Worked answer.** It might teach that wording. Evaluate on new case families with other unseen language and with policy questions that use similar words. Otherwise the original test is now part of model development. Next, inspect why text boundaries differ again when the input is fed to a language model's tokenizer.

## Sources

- Documents vocabulary fitting, count features, and n-gram settings. [scikit-learn 1.8, CountVectorizer](https://scikit-learn.org/1.8/modules/generated/sklearn.feature_extraction.text.CountVectorizer.html)
- Documents the logistic classifier and regularization defaults. [scikit-learn 1.8, LogisticRegression](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html)
- Explains preprocessing leakage and splitting before fitting. [scikit-learn 1.8, Common pitfalls](https://scikit-learn.org/1.8/common_pitfalls.html)

Verified on: 2026-12-29
