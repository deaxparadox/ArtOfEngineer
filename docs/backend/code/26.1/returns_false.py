from provider import CardDeclined, charge


def pay(card, amount):
    try:
        charge(card, amount)
        return True
    except (CardDeclined, TimeoutError):
        return False


def checkout(card):
    seats = {"A7": "held"}
    pay(card, 500)                  # the answer is ignored
    seats["A7"] = "sold"
    return seats


if __name__ == "__main__":
    print("empty-card ->", checkout("empty-card"))
    for card in ("empty-card", "slow-network"):
        print(f"pay({card!r}) -> {pay(card, 500)}")
