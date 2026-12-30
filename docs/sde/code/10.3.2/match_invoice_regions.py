def intersection_over_union(first, second):
    left_a, top_a, right_a, bottom_a = first
    left_b, top_b, right_b, bottom_b = second
    area_a = (right_a - left_a) * (bottom_a - top_a)
    area_b = (right_b - left_b) * (bottom_b - top_b)
    overlap_width = max(0, min(right_a, right_b) - max(left_a, left_b))
    overlap_height = max(0, min(bottom_a, bottom_b) - max(top_a, top_b))
    overlap = overlap_width * overlap_height
    return overlap / (area_a + area_b - overlap)


def count_pairings(expected, proposed, threshold):
    remaining = set(range(len(expected)))
    matched = 0
    for score, label, box in sorted(proposed, key=lambda item: item[0], reverse=True):
        candidates = [(i, intersection_over_union(box, expected[i][1]))
                      for i in sorted(remaining) if expected[i][0] == label]
        best = max(candidates, key=lambda candidate: candidate[1], default=None)
        if best is not None and best[1] >= threshold:
            remaining.remove(best[0])
            matched += 1
    return matched, len(proposed) - matched, len(remaining)


def main():
    amount_box = (210, 720, 290, 740)
    shifted = (230, 720, 310, 740)
    earlier = (650, 720, 730, 740)
    expected = [("current_due", amount_box), ("prior_balance", earlier)]
    proposed = [(0.97, "current_due", shifted), (0.90, "current_due", amount_box),
                (0.89, "current_due", earlier)]
    assert intersection_over_union(amount_box, shifted) == 0.6
    assert intersection_over_union(amount_box, earlier) == 0.0
    for threshold in (0.5, 0.75):
        matched, extra, missed = count_pairings(expected, proposed, threshold)
        assert (matched, extra, missed) == (1, 2, 1)
        print(f"IoU threshold {threshold}: matched={matched}, extra={extra}, missed={missed}")
    assert count_pairings(expected, proposed[:1], 0.75) == (0, 1, 2)


if __name__ == "__main__":
    main()
