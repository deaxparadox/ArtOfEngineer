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
