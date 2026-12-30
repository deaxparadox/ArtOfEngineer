from errors import BookingError, PaymentDeclined, PaymentUnknown
from provider import CardDeclined, charge


def pay(card, amount):
    """Return a charge id, or raise a BookingError."""
    try:
        return charge(card, amount)
    except CardDeclined as error:
        raise PaymentDeclined(str(error)) from error
    except TimeoutError as error:
        raise PaymentUnknown("provider did not answer") from error


def checkout(seats, seat, card):
    seats[seat] = "held"
    try:
        charge_id = pay(card, 500)
    except PaymentDeclined:
        del seats[seat]                    # safe: nothing was taken
        raise
    seats[seat] = f"sold ({charge_id})"


def handle_request(seats, seat, card):
    """The edge of the program: turn outcomes into replies."""
    try:
        checkout(seats, seat, card)
    except PaymentDeclined as error:
        return 402, f"declined: {error}"
    except PaymentUnknown:
        return 202, "confirming your payment"
    return 200, "seat confirmed"


if __name__ == "__main__":
    for card in ("good-card", "empty-card", "slow-network"):
        seats = {}
        print(card, handle_request(seats, "A7", card), seats)
