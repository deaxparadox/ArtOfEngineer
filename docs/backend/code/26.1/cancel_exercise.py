from errors import BookingError


class RefundFailed(BookingError):
    pass                        # the provider never got the request


class RefundUnknown(BookingError):
    pass                        # the money may already be back


def cancel(seats, seat, refund):
    """Refund first; give the seat up only when that succeeds."""
    charge_id = seats[seat]
    try:
        refund(charge_id)
    except ConnectionRefusedError as error:
        raise RefundFailed(f"refund of {charge_id} failed") from error
    except (TimeoutError, ConnectionError) as error:
        raise RefundUnknown(f"check refund of {charge_id}") from error
    del seats[seat]


if __name__ == "__main__":
    def down(charge_id):
        raise ConnectionRefusedError("provider down")

    def silent(charge_id):
        raise TimeoutError("no reply")

    seats = {"A7": "ch-1"}
    for refund in (down, silent):
        try:
            cancel(seats, "A7", refund)
        except BookingError as error:
            print(error, "| seats:", seats)
    cancel(seats, "A7", lambda charge_id: None)
    print("seats:", seats)
