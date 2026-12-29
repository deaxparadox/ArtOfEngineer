<a id="topic-8-9-4"></a>
# 8.9.4 Gradients and basic statistical estimation

Guide wants a rough way to estimate the latency cost of reading a longer policy packet. Two synthetic observations suggest doubling the number of pages doubles the time. A slope of zero predicts no cost at all. The slope can move upward or downward, and the developer wants a rule that chooses a direction before trying dozens of values.

## 8.9.4.1 Use a small change to learn which direction helps

Let `x` be the packet's page count, `y` a measured time in illustrative units, and `w` the predicted time per page. The simplified model predicts `w×x`. For observations `(1, 2)` and `(2, 4)`, the **mean squared error** averages the squares of the prediction errors. With `w=0`, the loss is `(4+16)/2 = 10`. At `w=1` it falls to `(1+4)/2 = 2.5`.

A **derivative** is the rate at which a function changes near a point. For one row, raising `w` changes the error `wx-y` at rate `x`. Squaring the error adds a factor of twice that error. This is the **chain rule**, multiplying the rates for the composed operations. Thus the derivative of the mean loss is `(2/n) Σ xᵢ(wxᵢ-yᵢ)`. At zero the row contributions before division are `-4` and `-16`, so the slope is `-10`. Moving to the right a little should reduce the loss.

A **gradient** collects those derivatives for all parameters, treating the other parameters as fixed when differentiating each one. For a model with slope and intercept there are two entries. **Gradient descent** subtracts a positive multiple of the gradient. The multiplier is the **learning rate**, which controls how large a step we take. At a rate of `0.1` the first update is `0 − 0.1×(-10) = 1`. The gradient becomes `-5`, then the next update reaches `1.5`. The gradient gives local direction. A much larger step can overshoot and increase the loss.

## 8.9.4.2 Check the derivative and separate it from sampling error

Use a **central finite difference**, evaluating the loss a small distance on either side of the point and dividing the difference by the total spacing. This gives a numerical check on the analytic derivative. If the step is large it averages across too much curvature. If it is extremely small, floating-point subtraction can lose precision. The fixture uses `delta = 1e-5` and verifies agreement at its initial point.

```python
numeric = (loss(weight + delta, examples) - loss(weight - delta, examples)) / (2 * delta)
weight -= 0.1 * derivative(weight, examples)
```

A precise minimum on two rows is different from a reliable estimate for deployment. An **estimator** is a rule that calculates an unknown population quantity from a sample. To estimate a miss rate, record one for a missed deadline and zero otherwise and take the sample mean. Here three of five outcomes miss, giving 0.60. Under independent, identically distributed binary observations, plugging this estimate into `sqrt(p(1-p)/n)` gives an estimated **standard error** of about 0.219. Standard error describes the fluctuation of an estimate across repeated samples. This tiny sample is too small to rely on a simple normal-approximation interval. A Wilson interval is an option under binomial assumptions. For repeated turns from the same sessions or tenants, use a design that respects dependence and report the population represented by the sample.

Run `python code/8.9.4/fit_latency_slope.py` with Python 3.13. Both data sets are synthetic. The slope fit demonstrates a gradient update, and the binary sample demonstrates estimating a population rate. [fit_latency_slope.py](code/8.9.4/fit_latency_slope.py)

```python file=fit_latency_slope.py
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
```

The loss fell from 10 to 2.5 and then to 0.625. That verifies the small computation. It supplies no evidence that real packet latency is linear in pages. [6.9.3](QA-6.9.3-controlled-paired-evaluation.md#topic-6-9-3) develops a paired evaluation when the same cases are exposed to a baseline and a candidate change.

## 8.9.4.3 Try a step that crosses the minimum

Use learning rate 0.4 at `w=0`. What happens?

**Worked answer.** The update sends `w` to 4. The errors become 2 and 4, so the mean squared loss is 10 again. The step crossed the minimum at 2 and landed the same distance away. A useful optimization check measures the new loss as well as the gradient that predicted the direction.

## Sources

- Derives iterative gradient descent for a linear model. [Google Machine Learning Crash Course, Gradient descent](https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent)
- Describes intervals for binomial proportions and the small-sample limitations of a normal approximation. [NIST Engineering Statistics Handbook, Confidence intervals for a proportion](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm)

Verified on: 2026-12-29
