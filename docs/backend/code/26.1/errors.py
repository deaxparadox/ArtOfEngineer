class BookingError(Exception):
    """Base class: something the booking code expects to happen."""


class PaymentDeclined(BookingError):
    pass                        # no money moved: release the seat


class PaymentUnknown(BookingError):
    pass                        # money may have moved: keep the hold
