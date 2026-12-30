from fractions import Fraction


def edit_distance(reference, prediction):
    previous = list(range(len(prediction) + 1))
    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, observed in enumerate(prediction, 1):
            delete = previous[j] + 1
            insert = current[j - 1] + 1
            substitute = previous[j - 1] + (expected != observed)
            current.append(min(delete, insert, substitute))
        previous = current
    return previous[-1]


def corpus_error_rate(pairs):
    total_edits = 0
    units = 0
    for reference, prediction in pairs:
        total_edits += edit_distance(reference, prediction)
        units += len(reference)
    if units == 0:
        return None
    return Fraction(total_edits, units)


def main():
    reference = "AMOUNT DUE $138.00"
    prediction = "AMOUNT DUE $136.00"
    assert edit_distance(reference, prediction) == 1
    assert edit_distance(reference.split(), prediction.split()) == 1
    cer = corpus_error_rate([(reference, prediction)])
    wer = corpus_error_rate([(reference.split(), prediction.split())])
    assert (cer, wer) == (Fraction(1, 18), Fraction(1, 3))
    print(f"amount line: CER={cer} WER={wer}")

    assert edit_distance("TAX", "TX") == 1
    assert edit_distance("TAX", "TAX.") == 1
    assert corpus_error_rate([("TAX", "TAX"), ("", "PAID")]) == Fraction(4, 3)
    assert corpus_error_rate([("", "PAID")]) is None
    print("deletion, insertion, and empty-reference cases checked")


if __name__ == "__main__":
    main()
