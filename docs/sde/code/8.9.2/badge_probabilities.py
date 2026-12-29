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
