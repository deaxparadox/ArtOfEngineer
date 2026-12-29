<a id="topic-8-9-7"></a>
# 8.9.7 Overfitting and precision/recall

Guide's router fits a flexible model to recognize when a user needs the exact badge record. Training accuracy rises after adding rare phrases and case IDs. New coordinators use different wording, and the model misses requests that are clearly about a particular badge. Meanwhile, the dashboard still shows respectable accuracy because most requests never needed a live read.

## 8.9.7.1 Distinguish a fitting problem from a decision problem

**Overfitting** happens when a model fits specific patterns in its training data that fail to generalize to the population the service cares about. A router can memorize request templates while missing new phrasings. One clue is that training loss keeps falling while valid held-out loss rises. Before reducing model complexity, check that the [split in 8.9.6](QA-8.9.6-train-validation-test-splits-and-leakage.md#topic-8-9-6) really separates cases and that the labels mean the same thing in both populations. A rollout to a new tenant can also introduce a genuine distribution shift.

A **learning curve** compares training and validation behavior as the amount of training data changes. If both scores are poor, investigate missing features, labels, and the model's ability to fit the relationship. If training is strong and validation remains weak, test a simpler feature set, regularization that penalizes unnecessary complexity, or more independent training families. A separate **validation curve** compares performance while varying a specific setting, such as regularization strength. Use the validation split to choose, then report the selected system on a fresh test split.

A fitted model also needs an operating point. Holding its scores fixed while changing the threshold can change which mistakes the system makes. A threshold change cannot make the representation understand a paraphrase it scores low with every irrelevant case.

## 8.9.7.2 Count the errors the product actually cares about

Positive means a case that needs a live lookup. A **true positive** is a needed lookup that Guide selected. A **false positive** is a selected lookup when another route would suffice. A **false negative** is a missed needed lookup. A **true negative** is a case correctly left off that route. Predicting no lookup for all 200 cases gives `160/200 = 0.80` accuracy. It misses every live lookup, which can leave a user relying on an impossible-to-verify expiry.

**Precision** asks what fraction of selected lookups were needed. **Recall** asks what fraction of all needed lookups were selected. At threshold 0.8 the fixture selects 20 needed lookups and five unnecessary ones. Precision is `20/25 = 0.80`, recall is `20/40 = 0.50`. At threshold 0.5, 10 true positives and 15 false positives enter. Precision becomes 0.60, recall 0.75. The lower threshold prevents some missed reads and admits more costly or sensitive lookups that Guide must still authorize.

| Threshold | True positive | False positive | False negative | Precision | Recall |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.8 | 20 | 5 | 20 | 0.80 | 0.50 |
| 0.5 | 30 | 20 | 10 | 0.60 | 0.75 |
| 1.0 | 0 | 0 | 40 | Undefined | 0 |

For the fixed labeled cases, lowering the threshold can only increase or preserve recall. Precision depends on the mix of new cases. **F1** is the harmonic mean `2PR/(P+R)` of precision `P` and recall `R`. It favors settings where both are useful, but it does not express Guide's particular costs for a missed necessary lookup and an unnecessary one. Select a threshold using acceptable error rates and the operational cost of each path. Case resolution and permissions are still independent of the model's threshold.

## 8.9.7.3 Sweep three operating points

Each bucket in the Python example contains the score and known counts for both labels. Predict lookup for every case in a bucket whose score is at least the threshold, and add its outcomes to the positive columns. The rest go to the negative columns.

```python
if bucket.score >= threshold:
    tp += bucket.actual_lookup
    fp += bucket.actual_other
else:
    fn += bucket.actual_lookup
    tn += bucket.actual_other
```

Run `python code/8.9.7/route_thresholds.py` with Python 3.13. The prepared scores make the operating-point comparison reproducible. They are not estimates of a fitted model. [route_thresholds.py](code/8.9.7/route_thresholds.py)

```python file=route_thresholds.py
"""Evaluate lookup routing thresholds on labeled fixture counts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Bucket:
    score: float
    actual_lookup: int
    actual_other: int


def count_at_threshold(buckets, threshold):
    tp = fp = fn = tn = 0
    for bucket in buckets:
        if bucket.score >= threshold:
            tp += bucket.actual_lookup
            fp += bucket.actual_other
        else:
            fn += bucket.actual_lookup
            tn += bucket.actual_other
    return tp, fp, fn, tn


def main():
    buckets = (Bucket(0.9, 20, 5), Bucket(0.6, 10, 15), Bucket(0.2, 10, 140))
    for threshold, expected in (
        (0.8, (20, 5, 20, 155)),
        (0.5, (30, 20, 10, 140)),
        (1.0, (0, 0, 40, 160)),
    ):
        tp, fp, fn, tn = count_at_threshold(buckets, threshold)
        assert (tp, fp, fn, tn) == expected
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        print(f"{threshold}: precision={precision}, recall={recall}")


if __name__ == "__main__":
    main()
```

The program printed the precision and recall shown above, using `None` for a zero denominator. In a real evaluation inspect error rates by request category, tenant, and ambiguous reference. Choose thresholds against validation data and defer the test comparison until the choice is frozen.

## 8.9.7.4 Try it when accuracy and recall disagree

At 0.8, accuracy is `175/200`, higher than the `170/200` at 0.5. Which threshold should ship?

**Worked answer.** Accuracy assigns the same cost to each mistake. The lower threshold recovers ten necessary lookups at the cost of 15 unnecessary ones. Replay both settings and evaluate which service outcomes and costs matter under the same access rules. If neither is acceptable, inspect the scores themselves and train against a representation that separates the errors better.

## Sources

- Explains learning and validation curves and how low or high model capacity can affect performance. [scikit-learn 1.8, Validation curves](https://scikit-learn.org/1.8/modules/learning_curve.html)
- Defines classification precision, recall, and F-scores. [scikit-learn 1.8, Metrics and scoring](https://scikit-learn.org/1.8/modules/model_evaluation.html)

Verified on: 2026-12-29
