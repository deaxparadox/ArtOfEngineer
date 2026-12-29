<a id="topic-8-9-8"></a>
# 8.9.8 Supervised learning and optimization

A developer hardcodes `0.60` for requests containing “my badge” and looks up another rate for requests without it. This works with one binary phrase feature. The next design adds whether a visit is selected and whether the user asks for actual status. A separate count for every combination soon leaves groups with little data. Guide needs a small model that can share statistical evidence across feature combinations.

## 8.9.8.1 Turn labeled examples into a training objective

**Supervised learning** fits a function from input features to target labels on examples whose outcomes are known. Here human reviewers labeled whether a live read was needed. **Logistic regression** gives an input a real-valued score `z = wx + b`, with feature `x`, weight `w`, and bias `b`. Its **sigmoid** converts that score into probability `p = 1/(1+exp(-z))`. At zero, `p=0.5`. As the score rises, the probability increases. With multiple features, the score sums feature-weight products and adds the bias. This model shares coefficients across combinations.

A positive label contributes `-ln p` to the loss and a negative one contributes `-ln(1-p)`. Their average is the binary cross-entropy from [8.9.3](QA-8.9.3-entropy-and-cross-entropy.md#topic-8-9-3), now in nats. The derivative of that per-example loss with respect to the score is `p-y`, where `y` is the zero-or-one label. To see where it comes from, rewrite loss as `ln(1+exp(z)) - y×z`. The first term has derivative `p`, and the second contributes `-y`. With the [chain rule from 8.9.4](QA-8.9.4-gradients-and-basic-statistical-estimation.md#topic-8-9-4), weight and bias receive `(p-y)×x` and `p-y`.

## 8.9.8.2 Watch the first batch update

The fixture uses the [200 cases from 8.9.2](QA-8.9.2-probability-and-conditional-probability.md#topic-8-9-2). With no signal, 10 of 150 need a live lookup. With the signal, 30 of 50 do. Grouping identical feature rows lets us add their errors directly. At initial `w=b=0`, the first group predicts 75 positives and the second predicts 25. Their signed errors are `75-10=65` and `25-30=-5`. Only the second group has feature value one, so the weight gradient is `-5/200 = -0.025`. The bias gradient is `(65-5)/200=0.3`. One step at learning rate 0.5 raises the weight to 0.0125 and lowers the bias to -0.15.

```python
error = count * sigmoid(score) - positives
gradient_w += error * feature
gradient_b += error
```

The first step can reduce predicted probability even in the signal-present group, since the bias shifts both groups down from an initial average of 0.5. As training proceeds, the weight differentiates the two groups. The code computes `softplus(z) = ln(1+exp(z))` using a stable equivalent to avoid exponentiating unbounded positive scores.

A **batch** is the set of training examples used for one update. This example always uses the entire fixture, so it is full-batch gradient descent. **Mini-batch** training uses subsets and yields a noisier estimate of the dataset-level gradient. The learning rate, batch size, number of updates, and regularization strength are training choices. Regularization adds a cost for certain parameter settings, such as large weights. When examples are separable, unregularized logistic training can keep increasing scores without a finite optimum. Both fixture groups contain both labels, so each fitted probability settles near its finite empirical proportion.

Run `python code/8.9.8/train_badge_router.py` with Python 3.13. [train_badge_router.py](code/8.9.8/train_badge_router.py)

```python file=train_badge_router.py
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
```

Training loss fell from 0.6931 to 0.3520 nats, with fitted lookup probabilities of 0.0667 and 0.6000. Both are within 0.001 of their empirical rates. These are training-set results. The threshold for routing is a separate decision based on validation outcomes, and permission checks run after the proposed route. The next lesson extends the fit to text features on a small held-out fixture.

## 8.9.8.3 Try taking the threshold into the training loop

A teammate wants to round `p` to 0 or 1 before calculating the loss. Why does that prevent the intended update?

**Worked answer.** Within most ranges, a small change in the score would leave a rounded label unchanged. Wrong confident labels can also produce infinite log loss. Train against the smooth probabilities or equivalent logit loss. Evaluate the discrete routing decision at a chosen threshold after training.

## Sources

- Derives linear scores and conversion to probabilities with sigmoid. [Google Machine Learning Crash Course, Calculating a probability with the sigmoid function](https://developers.google.com/machine-learning/crash-course/logistic-regression/sigmoid-function)
- Defines logistic loss and the role of regularization. [Google Machine Learning Crash Course, Logistic regression loss and regularization](https://developers.google.com/machine-learning/crash-course/logistic-regression/loss-regularization)

Verified on: 2026-12-29
