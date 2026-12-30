"""A pretend card provider. The card name decides what happens."""


class CardDeclined(Exception):
    pass


charged = []


def charge(card, amount):
    if card == "empty-card":
        raise CardDeclined("insufficient funds")
    charged.append((card, amount))
    if card == "slow-network":
        # the money moved, but the reply never reached us
        raise TimeoutError("no reply from provider")
    return f"ch-{len(charged)}"
