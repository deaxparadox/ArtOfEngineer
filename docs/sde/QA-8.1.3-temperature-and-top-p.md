<a id="topic-8-1-3"></a>
# 8.1.3 Temperature and top-p

Guide has the same Saturday policy passage in two runs. One answer begins “The shift supervisor…” and the other starts “Ask the shift supervisor…”. Both can convey the rule, but the team's output varies even when the supplied evidence stays fixed. Before trying a setting to make the wording more consistent, look at one decision the model makes while generating it.

## 8.1.3.1 Turn next-token scores into choices

A decoder-style language model estimates the next token given the input and the tokens generated so far. It produces one **logit**, an unnormalized score, for each possible next token. A **softmax** converts the scores to a probability distribution. It exponentiates each score and divides by the sum of the exponentials, giving nonnegative probabilities that sum to one. In the toy step below, the raw scores are chosen so that softmax gives the following probabilities. The names stand in for four candidate token IDs.

| Candidate | Probability before sampling controls |
| --- | ---: |
| `The` | 0.60 |
| `Ask` | 0.25 |
| `Contact` | 0.10 |
| `I` | 0.05 |

**Greedy decoding** takes the highest-scoring token at each step. **Sampling** draws one token according to a distribution. If the model samples `Ask`, that becomes part of its prefix. The scores it computes next are now conditioned on `Ask`, which can lead to a different continuation. A token's probability at this step expresses how likely the model is to pick that continuation under its current representation and settings. It provides no direct measurement of whether the completed policy claim will be correct.

## 8.1.3.2 Change the distribution, then decide how much to keep

**Temperature** scales the logits before softmax. With positive temperature `T`, divide each logit by `T`. At `T=1`, the scores produce the original probabilities. Lowering `T` enlarges the differences between scores after scaling, increasing the relative weight of the high-scoring tokens. Raising it shrinks the gaps. Positive scaling preserves their ranking. Greedy selection is the behavior approached as temperature tends to zero when there is one maximum. Providers and libraries differ in how they expose greedy generation or a setting of zero. The sampler here uses positive temperatures.

The implementation subtracts the largest score before exponentiating. This shifts every score by the same amount, so the weights change by a common factor that cancels during normalization. It also keeps the largest exponent at zero. At `T=0.5`, doubling all logit differences is equivalent to squaring the original probabilities and dividing by their squared sum. `The` gets `0.60² / (0.60² + 0.25² + 0.10² + 0.05²)`, or approximately `0.8276`.

**Top-p**, also called nucleus sampling, sorts candidates by probability and keeps the smallest leading group whose cumulative probability reaches or exceeds a threshold `p`. With `p=0.80` at `T=1`, `The` alone contributes `0.60`. Adding `Ask` reaches `0.85`, so the first two survive. Divide the surviving probabilities by `0.85` before drawing. The actual chances in this filtered distribution are about `0.706` and `0.294`. The token that crosses the threshold must be included. At `T=0.5`, `The` alone contributes about `0.828`, which is enough to fill the nucleus on this step.

Temperature changes relative weight, and top-p changes which choices remain. This exercise applies them in that order so you can follow their interaction. A fixed threshold can retain one token on a concentrated distribution and many on a flatter one. **Top-k** is a related filter that keeps a specified number of the highest-scoring candidates regardless of their combined mass. Check what controls your serving API supports and how it applies them before comparing settings.

## 8.1.3.3 Run one decoding step

The fixture starts with the four probabilities and derives toy logits with the natural logarithm, `log`. Exponentiating these scores at `T=1` restores the chosen probabilities after normalization. In the second function, `sorted` orders `(token, probability)` pairs by their second field. The loop records the token before checking the threshold, so `Ask` is present in `kept` when the running `mass` first reaches `0.85`.

```python
for token, probability in ranked:
    kept[token] = probability
    mass += probability
    if mass >= top_p:
        break
```

Run `python code/8.1.3/decode_one_step.py` with Python 3.13. `Random(42).choices` draws repeatedly with the retained weights. The script samples the **same** toy step six times. It does not generate a sequence of six tokens, since that would require the model to recompute scores after each choice. [decode_one_step.py](code/8.1.3/decode_one_step.py)

```python file=decode_one_step.py
"""Explore temperature and nucleus sampling on a fixed toy distribution."""

from math import exp, isclose, log
from random import Random


def softmax(logits, temperature):
    if temperature <= 0:
        raise ValueError("temperature must be positive for this sampler")
    peak = max(logits.values())
    weights = {token: exp((score - peak) / temperature) for token, score in logits.items()}
    total = sum(weights.values())
    return {token: weight / total for token, weight in weights.items()}


def nucleus(probabilities, top_p):
    if not 0 < top_p <= 1:
        raise ValueError("top_p must be in (0, 1]")
    if top_p == 1:
        return probabilities.copy()

    ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
    kept = {}
    mass = 0.0
    for token, probability in ranked:
        kept[token] = probability
        mass += probability
        if mass >= top_p:
            break
    return {token: probability / mass for token, probability in kept.items()}


def main():
    base = {"The": 0.60, "Ask": 0.25, "Contact": 0.10, "I": 0.05}
    logits = {token: log(probability) for token, probability in base.items()}
    original = softmax(logits, 1.0)
    cooler = softmax(logits, 0.5)
    first_nucleus = nucleus(original, 0.80)
    second_nucleus = nucleus(cooler, 0.80)
    assert all(isclose(original[token], p) for token, p in base.items())
    assert list(first_nucleus) == ["The", "Ask"]
    assert isclose(first_nucleus["Ask"], 0.25 / 0.85)
    assert second_nucleus == {"The": 1.0}
    assert nucleus(original, 1.0) == original

    rng = Random(42)
    draws = rng.choices(list(first_nucleus), weights=list(first_nucleus.values()), k=6)
    assert set(draws) <= first_nucleus.keys()
    print(f"T=1.0, p=0.80: {first_nucleus['The']:.4f} The, {first_nucleus['Ask']:.4f} Ask")
    print(f"T=0.5: The={cooler['The']:.4f}; p=0.80 keeps {list(second_nucleus)}")
    print(f"Six seeded choices from the first nucleus: {draws}")


if __name__ == "__main__":
    main()
```

The run reported probabilities `0.7059` and `0.2941` in the first nucleus, and kept only `The` in the second. At `p=1`, the script leaves the distribution intact. The seeded draws are reproducible for this fixture and Python version. For an evaluation of real answers, record the effective generation settings, compare the same authorized context and rubric, and use enough repeated trials to see whether a setting affects the outcomes you care about.

## 8.1.3.4 Try it when the top token begins a false claim

Guide's highest-scoring continuation begins a sentence saying that the facilities coordinator approves Saturday entry. The authorized rule names the shift supervisor. Would a lower temperature fix the grounding problem?

**Worked answer.** With the same logits, lowering temperature puts more weight on the highest-scoring continuation at that step. It can make the bad beginning more frequent. Check which applicable, authorized evidence reached the model and whether the final claim follows it. Use the sampling controls when the question concerns variation in generation. To improve the inputs themselves, Guide needs a way to find passages even when users use different words from the policy.

## Sources

- [The Curious Case of Neural Text Degeneration](https://arxiv.org/abs/1904.09751). Holtzman et al., 2020. Introduces nucleus sampling and studies how decoding affects text generated by the same model.
- [Transformers generation utilities](https://huggingface.co/docs/transformers/main/en/internal/generation_utils). Hugging Face documents temperature, top-p, and related filters in a concrete library implementation.

Verified on: 2026-12-28
