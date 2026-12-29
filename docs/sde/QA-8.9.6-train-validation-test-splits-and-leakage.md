<a id="topic-8-9-6"></a>
# 8.9.6 Train/validation/test splits and leakage

Guide's badge router learned from “When does badge `B-1` expire?” The test set contains “Until when is `B-1` valid?” A different row ID makes the test look independent, but the two questions were written from the same case. The high test score might show that Guide can recognize one familiar scenario. The release decision concerns new scenarios it has not seen.

## 8.9.6.1 Decide what must be new at evaluation time

The **training set** is used to fit learned parameters and training-derived features. The **validation set** guides design choices such as a threshold, the choice of feature representation, or when to stop training. The **test set** estimates performance after those choices are frozen. Looking repeatedly at test errors to choose the next model makes test feedback part of development. Get a new held-out set before using that revised model's score as an independent release estimate.

**Leakage** occurs when fitting or evaluation uses information that would be unavailable at the stated decision boundary. In Guide, paraphrases of a case can carry the same hidden clues. A case family includes questions that share the underlying visit, source-derived answer pattern, or synthetic template relevant to the experiment. Partition those families together for an evaluation of unseen families. If the release question is future behavior, use a chronological split that prevents newer labels and records leaking into earlier decisions. A time split and a group split answer different questions. A case family spanning the cut needs an explicit rule consistent with the use being tested. [6.9.2](QA-6.9.2-held-out-sets-leakage-and-annotation.md#topic-6-9-2) gives a broader annotation and leakage review.

For evaluation against the release's current manuals, Guide may legitimately index the approved `W10` text. That is available at deployment. Placing reviewers' test answers or a later revision in the search index would change what the evaluated system could know. Keep the allowed corpus, effective dates, and authorization policy distinct from the test label store.

## 8.9.6.2 Keep preprocessing inside the training boundary

Fitting a vocabulary, estimating a scaling mean, filling missing values from a sample average, and selecting features all learn from data. Fit those transformations on the training partition and apply the fitted transformation to validation and test. In cross-validation, which repeats training and validation on rotating subsets, fit them inside each training fold. A pipeline ties feature fitting to model fitting so the application can enforce that order. Stratification can help represent rare labels, but preserving group or time boundaries takes priority when they define independence.

This example audits membership after the split. An identifier `case_id` detects exact repeats. `family` catches the harder case of two identifiers from the same source. In Python, `setdefault` returns the existing owner for a family, or records the current partition the first time the family appears.

```python
previous = owners.setdefault(item.family, partition)
if previous != partition:
    problems.append(f"{item.family}: {previous} and {partition}")
```

Run `python code/8.9.6/audit_split_groups.py` with Python 3.13. The fixture reports the row split involving `B-1` and `B-2` as an overlap. Assigning both to training leaves the validation and test families separate. [audit_split_groups.py](code/8.9.6/audit_split_groups.py)

```python file=audit_split_groups.py
"""Audit row and family boundaries in a prepared Guide evaluation split."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    case_id: str
    family: str


def audit(splits):
    owners = {}
    seen_ids = set()
    problems = []
    for partition, records in splits.items():
        for item in records:
            if item.case_id in seen_ids:
                problems.append(f"duplicate case: {item.case_id}")
            seen_ids.add(item.case_id)
            previous = owners.setdefault(item.family, partition)
            if previous != partition:
                problems.append(f"{item.family}: {previous} and {partition}")
    return problems


def main():
    badge = Example("B-1", "badge-expiry-case")
    paraphrase = Example("B-2", "badge-expiry-case")
    policy = Example("P-1", "policy-effective-date")
    review = Example("R-1", "draft-status-case")

    by_row = {"train": [badge], "validation": [policy], "test": [paraphrase, review]}
    by_family = {"train": [badge, paraphrase], "validation": [policy], "test": [review]}
    assert audit(by_row) == ["badge-expiry-case: train and test"]
    assert audit(by_family) == []
    assert "duplicate case: B-1" in audit({"train": [badge], "test": [badge]})
    print("Row split:", audit(by_row))
    print("Family split:", audit(by_family))


if __name__ == "__main__":
    main()
```

Passing this audit only checks the known family labels. Review how the labels were assigned, look for near-duplicate language and shared source derivation, and record which data transformations were fitted inside the partition. The fixture's tiny partitions illustrate independence and cannot support a representative performance estimate.

## 8.9.6.3 Try it when future information had no target label

The team built its text vocabulary on all messages, excluding all test labels. Would that satisfy the intended protocol?

**Worked answer.** If evaluation intends to simulate vocabulary fitting before those messages arrive, it gives the pipeline knowledge of the held-out inputs. Fit on training alone and then transform the held-out messages. If the deployment explicitly adapts to unlabeled target inputs, state that setting and evaluate its adaptation procedure separately. Once the split is credible, compare generalization and look at the errors that accuracy hides.

## Sources

- Shows how preprocessing outside a training split introduces leakage and how pipelines prevent it. [scikit-learn 1.8, Common pitfalls and recommended practices](https://scikit-learn.org/1.8/common_pitfalls.html)
- Describes splitting on groups rather than rows. [scikit-learn 1.8, GroupShuffleSplit](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.GroupShuffleSplit.html)

Verified on: 2026-12-29
