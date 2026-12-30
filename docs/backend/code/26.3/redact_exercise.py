import logging

from jsonlog import setup

log = logging.getLogger("theatre")


def masked(card_number):
    if len(card_number) < 12:        # too short to show any of it
        return "****"
    return "****" + card_number[-4:]


def record_payment(order_id, card_number):
    log.info("card %s accepted", masked(card_number),
             extra={"order_id": order_id})


if __name__ == "__main__":
    setup()
    record_payment("o-1", "4111111111111111")
