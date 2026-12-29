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
