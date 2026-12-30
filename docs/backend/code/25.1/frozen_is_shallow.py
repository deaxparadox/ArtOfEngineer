from dataclasses import FrozenInstanceError, dataclass


@dataclass(frozen=True)
class Booking:
    name: str
    seats: list


booking = Booking("Asha", ["A7", "A8"])
try:
    booking.name = "Ben"
except FrozenInstanceError:
    print("rebinding a field: refused")
booking.seats.append("A9")
print("seats after append:", booking.seats)


@dataclass(frozen=True)
class SafeBooking:
    name: str
    seats: tuple


safe = SafeBooking("Asha", ("A7", "A8"))
print("has append:", hasattr(safe.seats, "append"))
