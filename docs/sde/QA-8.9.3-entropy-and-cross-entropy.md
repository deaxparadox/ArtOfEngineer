<a id="topic-8-9-3"></a>
# 8.9.3 Entropy and cross-entropy

Two versions of Guide choose the same route on a batch. Both favor a live badge lookup. One assigns it probability 0.51, the other 0.75. Their yes-or-no answers match, yet they express different beliefs about which outcome will occur. If the team tracks only the winning label, it cannot tell which set of probabilities better describes what witnesses labeled.

## 8.9.3.1 Assign a cost after observing the outcome

In a small illustrative cohort, three of four requests require a live lookup and one does not. Treat those frequencies as the reference distribution `p = (0.75, 0.25)` over lookup and no lookup. A model supplies its distribution `q` over the same two outcomes in the same order. The loss when outcome `i` occurs is `-log₂(qᵢ)`. A prediction of one costs zero bits if correct. A prediction of one quarter costs two bits when that outcome occurs. The negative logarithm penalizes assigning very little probability to what actually happened. With natural logarithms the unit is the **nat** instead of the bit.

**Entropy** is the expected information of the outcome under its own distribution. For this cohort the lookup outcome contributes `0.75 × (-log₂ 0.75)` and the other contributes `0.25 × 2`. The sum is about 0.811 bits. A fair choice between the same two labels has one bit of entropy. A certain outcome has zero. This describes uncertainty in the outcome distribution, before choosing any model to predict it.

## 8.9.3.2 Score a different distribution on the same outcomes

**Cross-entropy** keeps the observed frequencies but uses the model's probabilities in the logarithm. Draw an outcome from `p` and pay the information cost assigned by `q`. For a uniform predictor, both observations cost one bit, so any mixture averages to one bit. For the reversed predictor `q = (0.25, 0.75)`, the common lookup outcome costs two bits and takes three quarters of the weight. The resulting cross-entropy is about 1.604 bits.

| Predicted lookup probability | What happens to the common label | Average loss |
| ---: | --- | ---: |
| 0.75 | Assigned probability 0.75 | 0.811278 bits |
| 0.50 | Assigned probability 0.50 | 1 bit |
| 0.25 | Assigned probability 0.25 | 1.603759 bits |
| 1.00 | Rare no-lookup label gets zero | Infinite |

The difference `H(p, q) - H(p)` is **Kullback–Leibler divergence**, the expected extra log loss from using `q` instead of `p`. It is nonnegative and generally asymmetric. It measures a mismatch between distributions. When there is one known label per row, average the negative log probability of the true label over rows. Two classifiers can agree on every winning class while that loss differs. Probability magnitude has practical consequences when a router uses its confidence to ask a clarifying question or reserve a more costly path.

The same idea applies to token training. At each position use the known next token and the model's probabilities given the earlier tokens. The mean negative log probability is a token-level objective. **Perplexity** is the exponential of mean log loss in matching units, such as `2**loss_in_bits`. Its comparison depends on tokenization and evaluation data. It cannot establish whether Guide used current policy evidence or respected authorization.

## 8.9.3.3 Run the weighting directly

In the code, an event of zero reference weight contributes zero. When the reference weight is positive and the predicted probability is zero, the loss is unbounded. The loop expects already-normalized and aligned discrete distributions. Real model training usually computes log probabilities from **logits**, the real-valued scores before normalization, using a stable log-softmax or a fused loss to avoid rounding tiny probabilities to zero.

```python
if weight == 0:
    continue
if probability == 0:
    return inf
loss -= weight * log2(probability)
```

Run `python code/8.9.3/route_entropy.py` with Python 3.13. [route_entropy.py](code/8.9.3/route_entropy.py)

```python file=route_entropy.py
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
```

The output confirmed the three finite losses in the table. Changing only the predicted probabilities left the observed entropy unchanged. A lower loss on this sample rewards closer probabilistic predictions under this scoring rule. Whether that gain transfers to new callers needs held-out evaluation.

## 8.9.3.4 Try it with two identical routing decisions

All four decisions use the lookup route. Which probability is better on this cohort, 0.75 or 0.99?

**Worked answer.** Both choose lookup at a 0.5 threshold. The 0.99 predictor assigns 0.01 to the observed no-lookup case, costing roughly 6.64 bits on that row alone. Its average exceeds the entropy achieved by 0.75. To train a model to lower that loss, Guide needs a way to determine which parameter changes will help.

## Sources

- Shannon, 1948. Introduces probabilistic entropy and logarithmic information units. [A Mathematical Theory of Communication](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf)
- Gives entropy, relative entropy, and cross-entropy relationships. [SciPy, scipy.stats.entropy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.entropy.html)

Verified on: 2026-12-29
