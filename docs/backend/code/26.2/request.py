from dataclasses import dataclass

HOUSE = frozenset(f"A{n}" for n in range(1, 11))
MAX_SEATS = 6


class InvalidRequest(Exception):
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class BookingRequest:
    email: str
    seats: tuple


def parse_booking(data):
    """Turn untrusted data into a BookingRequest, or refuse."""
    if not isinstance(data, dict):
        raise InvalidRequest(["body must be an object"])
    problems = []
    extra = sorted(set(data) - {"email", "seats"})
    if extra:
        problems.append(f"unknown fields: {', '.join(extra)}")

    email = data.get("email")
    if not isinstance(email, str) or "@" not in email:
        problems.append("email: an address is required")

    seats = data.get("seats")
    if not isinstance(seats, list) or not all(
            isinstance(s, str) for s in seats):
        problems.append("seats: a list of seat names is required")
    elif not 1 <= len(seats) <= MAX_SEATS:
        problems.append(f"seats: choose 1 to {MAX_SEATS}")
    elif len(set(seats)) != len(seats):
        problems.append("seats: a seat is listed twice")
    elif unknown := sorted(set(seats) - HOUSE):
        problems.append(f"seats: no such seat {', '.join(unknown)}")

    if problems:
        raise InvalidRequest(problems)
    return BookingRequest(email, tuple(seats))
