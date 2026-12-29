"""Measure the uncertainty and prediction loss of two routes."""

from math import inf, isclose, log2


def cross_entropy(observed, predicted):
    loss = 0.0
    for weight, probability in zip(observed, predicted, strict=True):
        if weight == 0:
            continue
        if probability == 0:
            return inf
        loss -= weight * log2(probability)
    return loss


def main():
    observed = (0.75, 0.25)
    entropy = cross_entropy(observed, observed)
    uniform = cross_entropy(observed, (0.5, 0.5))
    reversed_choice = cross_entropy(observed, (0.25, 0.75))
    assert isclose(entropy, 0.8112781244591328)
    assert uniform == 1.0
    assert isclose(reversed_choice, 1.603759374819711)
    assert cross_entropy(observed, (1.0, 0.0)) == inf
    assert cross_entropy((1.0, 0.0), (1.0, 0.0)) == 0.0
    print(f"Observed entropy: {entropy:.6f} bits")
    print(f"Uniform prediction: {uniform:.6f} bits")
    print(f"Reversed prediction: {reversed_choice:.6f} bits")


if __name__ == "__main__":
    main()
