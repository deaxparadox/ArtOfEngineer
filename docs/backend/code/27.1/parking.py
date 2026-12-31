import threading
from dataclasses import dataclass

# For each vehicle: the spot kinds it may use, most preferred first.
ALLOWED = {
    "motorcycle": ("small", "medium", "large"),
    "car": ("medium", "large"),
    "van": ("large",),
}


class ParkingError(Exception):
    pass


@dataclass(frozen=True)
class Ticket:
    number: int
    plate: str
    spot: str
    kind: str          # the kind of spot taken
    entered: int       # minutes, from any fixed starting point


def hourly(minutes):
    """40 rupees for every hour or part of an hour."""
    return 40 * max(1, -(-minutes // 60))


class ParkingLot:
    def __init__(self, spots, fee=hourly, allowed=ALLOWED):
        """spots: {"medium": ["M1", "M2"], ...}"""
        self._free = {kind: list(names) for kind, names in spots.items()}
        self._fee = fee
        self._allowed = allowed
        self._open = {}            # ticket number -> Ticket
        self._issued = 0
        self._lock = threading.Lock()

    def park(self, plate, vehicle, now):
        with self._lock:
            if any(t.plate == plate for t in self._open.values()):
                raise ParkingError(f"{plate} is already inside")
            for kind in self._allowed[vehicle]:
                if self._free.get(kind):
                    break
            else:
                raise ParkingError(f"no spot for a {vehicle}")
            self._issued += 1
            ticket = Ticket(self._issued, plate,
                            self._free[kind].pop(0), kind, now)
            self._open[ticket.number] = ticket
            return ticket

    def leave(self, number, now):
        """Free the spot and return the amount to pay."""
        with self._lock:
            ticket = self._open.get(number)
            if ticket is None:
                raise ParkingError(f"no open ticket {number}")
            amount = self._fee(now - ticket.entered)  # may raise
            del self._open[number]
            self._free[ticket.kind].append(ticket.spot)
        return amount
