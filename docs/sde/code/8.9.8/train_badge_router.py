"""Fit a two-parameter logistic router from prepared counts."""

from math import exp, log1p


# Each row gives its feature, positive labels, and total observations.
ROWS = ((0, 10, 150), (1, 30, 50))


def sigmoid(score):
    if score >= 0:
        return 1 / (1 + exp(-score))
    odds = exp(score)
    return odds / (1 + odds)


def objective(weight, bias):
    loss = gradient_w = gradient_b = total = 0.0
    for feature, positives, count in ROWS:
        score = weight * feature + bias
        softplus = max(score, 0.0) + log1p(exp(-abs(score)))
        loss += count * softplus - positives * score
        error = count * sigmoid(score) - positives
        gradient_w += error * feature
        gradient_b += error
        total += count
    return loss / total, gradient_w / total, gradient_b / total


def main():
    weight = bias = 0.0
    initial, grad_w, grad_b = objective(weight, bias)
    assert (grad_w, grad_b) == (-0.025, 0.3)

    for iteration in range(2000):
        _, grad_w, grad_b = objective(weight, bias)
        weight -= 0.5 * grad_w
        bias -= 0.5 * grad_b
        if iteration == 0:
            assert (weight, bias) == (0.0125, -0.15)

    final, _, _ = objective(weight, bias)
    no_signal, has_signal = sigmoid(bias), sigmoid(weight + bias)
    assert final < initial
    assert abs(no_signal - 1 / 15) < 0.001 and abs(has_signal - 0.6) < 0.001
    print(f"Training loss: {initial:.4f} -> {final:.4f} nats")
    print(f"Estimated lookup rates: {no_signal:.4f}, {has_signal:.4f}")


if __name__ == "__main__":
    main()
