<a id="topic-8-9-2"></a>
# 8.9.2 Probability and conditional probability

Guide's team wants to route an exact badge lookup when a question asks about the caller's own badge. The phrase “my badge” catches many of those requests. It also occurs in questions about general rules, as in “What do I need to apply for my badge?” How much should seeing the phrase change Guide's expectation that a live read is needed?

## 8.9.2.1 Change the denominator when evidence arrives

A **probability** is a number from zero to one describing how likely an event is under a specified distribution. Here we can assign equal weight to each of 200 labeled requests in a synthetic sample. Call the event that a live lookup is needed `L`, and the event that the phrase signal appears `S`.

| Labeled requests | Need lookup | No lookup needed | Total |
| --- | ---: | ---: | ---: |
| Signal present | 30 | 20 | 50 |
| Signal absent | 10 | 140 | 150 |
| Total | 40 | 160 | 200 |

Before looking at the phrase, the empirical **base rate** is `P(L) = 40/200 = 0.20`. After observing the phrase, look only at the 50 requests that contain it. Thirty truly need the lookup, so `P(L | S) = 30/50 = 0.60`. The vertical bar reads “given.” These two fractions describe different populations, even though they use some of the same requests.

The reverse conditional `P(S | L)` asks which of the 40 live-lookup cases contain the phrase. It is `30/40 = 0.75`. Both conditional fractions have the same numerator because they refer to the same 30 requests with both events. They divide by different events. In general, `P(L | S) = P(L and S)/P(S)` when `P(S) > 0`. With zero observations of the condition, an empirical conditional proportion is undefined. Choose an explicit unknown outcome or build and validate an estimation method.

## 8.9.2.2 Move between the two views with Bayes' rule

The shared numerator has two expressions. The chance of both events is `P(L) × P(S | L)`, and it is also `P(S) × P(L | S)`. Equating them gives **Bayes' rule**. In this case the prior is the 0.20 lookup rate, the likelihood is the 0.75 signal rate among lookup cases, and the posterior given the observed signal is `0.75 × 0.20 / 0.25 = 0.60`.

The joint expression is a multiplication rule for conditional probabilities. Multiplying `P(L) × P(S)` would presume **independence**, meaning the occurrence of one event provides no information about the other. Here the observed joint proportion is `30/200 = 0.15` and the product of marginals is 0.05. The numbers give direct evidence against applying that shortcut to the fixture.

```python
likelihood = Fraction(lookup_with_signal, total_lookup)
posterior = Fraction(lookup_with_signal, total_signal)
assert posterior == likelihood * prior / signal
```

The program uses Python's `Fraction` to keep integer ratios exact. Run `python code/8.9.2/badge_probabilities.py` with Python 3.13. [badge_probabilities.py](code/8.9.2/badge_probabilities.py)

```python file=badge_probabilities.py
"""Read routing probabilities from a synthetic contingency table."""

from fractions import Fraction


def main():
    lookup_with_signal = 30
    no_lookup_with_signal = 20
    lookup_without_signal = 10
    no_lookup_without_signal = 140

    all_requests = (
        lookup_with_signal + no_lookup_with_signal
        + lookup_without_signal + no_lookup_without_signal
    )
    total_lookup = lookup_with_signal + lookup_without_signal
    total_signal = lookup_with_signal + no_lookup_with_signal

    prior = Fraction(total_lookup, all_requests)
    signal = Fraction(total_signal, all_requests)
    likelihood = Fraction(lookup_with_signal, total_lookup)
    posterior = Fraction(lookup_with_signal, total_signal)
    assert posterior == likelihood * prior / signal == Fraction(3, 5)
    assert Fraction(lookup_without_signal, all_requests - total_signal) == Fraction(1, 15)
    assert likelihood != posterior
    print(f"P(lookup) = {prior}")
    print(f"P(signal | lookup) = {likelihood}")
    print(f"P(lookup | signal) = {posterior}")


if __name__ == "__main__":
    main()
```

The output showed `1/5`, `3/4`, and `3/5`. The 20 signal-present negative examples need another route, such as explaining a general policy. A higher probability helps choose which fact to investigate. The application still resolves the visit and verifies access through the case checks in [8.3.4](QA-8.3.4-router-architectures.md#topic-8-3-4). Also check the counts for the deployment slice. A cohort of anonymous first-time callers may have a different base rate from people looking at a selected visit.

## 8.9.2.3 Try it where the base rate drops

Suppose live lookups account for only 5% of another cohort. The phrase still appears in 75% of live-lookup questions and 12.5% of other questions. What does the signal imply now?

**Worked answer.** The total probability of the signal is `0.05×0.75 + 0.95×0.125 = 0.15625`. The posterior is `0.0375/0.15625 = 0.24`. The signal rates conditional on each class stayed fixed, and the source population changed. Once Guide represents uncertainty with a probability distribution, it can measure how well a proposed distribution predicts the observed labels.

## Sources

- Develops conditional probability and the multiplication rule. [MIT 18.05, Probability Reading, Class 3](https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/mit18_05_s22_probability.pdf#page=17)
- Discusses independence and Bayes' rule in a machine learning setting. [Goodfellow, Bengio, and Courville, Probability and Information Theory](https://www.deeplearningbook.org/contents/prob.html)

Verified on: 2026-12-29
