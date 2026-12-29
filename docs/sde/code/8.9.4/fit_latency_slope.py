"""Verify a gradient update and estimate a synthetic miss rate."""

from math import isclose, sqrt


def loss(weight, examples):
    return sum((weight * x - target) ** 2 for x, target in examples) / len(examples)


def derivative(weight, examples):
    return 2 * sum(x * (weight * x - target) for x, target in examples) / len(examples)


def main():
    examples = ((1, 2), (2, 4))
    weight = 0.0
    delta = 1e-5
    numeric = (loss(weight + delta, examples) - loss(weight - delta, examples)) / (2 * delta)
    assert isclose(numeric, derivative(weight, examples), rel_tol=1e-9)

    for expected in (1.0, 1.5):
        weight -= 0.1 * derivative(weight, examples)
        assert isclose(weight, expected)
        print(f"w={weight:.1f}, loss={loss(weight, examples):.3f}")

    missed = (1, 0, 1, 0, 1)
    rate = sum(missed) / len(missed)
    estimated_se = sqrt(rate * (1 - rate) / len(missed))
    assert rate == 0.6
    print(f"miss rate={rate:.3f}, estimated SE={estimated_se:.3f}")


if __name__ == "__main__":
    main()
