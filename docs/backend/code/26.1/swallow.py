from provider import charge


def checkout(order):
    try:
        charge(order["card"], order["amout"])     # typo
        return "paid"
    except Exception:
        return "your card was declined"


if __name__ == "__main__":
    print(checkout({"card": "good-card", "amount": 500}))
