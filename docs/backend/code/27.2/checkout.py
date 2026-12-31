from booking import HoldExpired


class Declined(Exception):
    pass


def buy(show, gateway, hold_id, amount, now):
    """Charge for a hold. Refund if the hold died while we were paying."""
    reference = f"hold-{hold_id}"
    gateway.charge(reference, amount)          # may raise Declined
    try:
        return show.confirm(hold_id, now())
    except HoldExpired:
        gateway.refund(reference)
        raise
