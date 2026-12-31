import secrets
import threading

HOLD_SECONDS = 300


class SeatTaken(Exception):
    pass


class HoldExpired(Exception):
    pass


class Show:
    def __init__(self, seats):
        self._free = set(seats)
        self._holds = {}         # hold id -> (email, seats, expires)
        self._sold = {}          # seat -> email
        self._confirmed = {}     # hold id -> seats bought with it
        self._lock = threading.Lock()

    def _release_expired(self, now):
        for hold_id, (_, seats, expires) in list(self._holds.items()):
            if now >= expires:
                del self._holds[hold_id]
                self._free |= seats

    def hold(self, email, seats, now):
        """Take all the seats for a few minutes, or none of them."""
        wanted = set(seats)
        if not wanted:
            raise ValueError("choose at least one seat")
        with self._lock:
            self._release_expired(now)
            if missing := wanted - self._free:
                raise SeatTaken(", ".join(sorted(missing)))
            self._free -= wanted
            hold_id = secrets.token_urlsafe(12)    # hard to guess
            self._holds[hold_id] = (email, wanted, now + HOLD_SECONDS)
            return hold_id

    def confirm(self, hold_id, now):
        """Turn a live hold into a sale. Safe to call again."""
        with self._lock:
            if hold_id in self._confirmed:
                return self._confirmed[hold_id]
            self._release_expired(now)
            if hold_id not in self._holds:
                raise HoldExpired("this hold is no longer held")
            email, seats, _ = self._holds.pop(hold_id)
            for seat in seats:
                self._sold[seat] = email
            self._confirmed[hold_id] = sorted(seats)
            return self._confirmed[hold_id]

    def available(self, now):
        with self._lock:
            self._release_expired(now)
            return sorted(self._free)
