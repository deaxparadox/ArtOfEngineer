from ledger import split


def by_weight(total, weights):
    """Shares in proportion to whole-number weights."""
    whole = sum(weights.values())
    if whole <= 0 or min(weights.values()) < 0:
        raise ValueError("weights must be positive or zero, not all zero")
    shares = {p: total * w // whole for p, w in weights.items()}
    left = total - sum(shares.values())
    # who lost most by rounding down gets the spare paise first
    order = sorted(weights, key=lambda p: -(total * weights[p] % whole))
    for person in order[:left]:
        shares[person] += 1
    return shares


if __name__ == "__main__":
    print(by_weight(10000, {"asha": 2, "ben": 1}))
    print(by_weight(100, {"asha": 1, "ben": 1, "chen": 1}))
    print(by_weight(10, {"asha": 2, "ben": 1, "chen": 1, "dev": 0}))
