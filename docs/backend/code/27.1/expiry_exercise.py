from datetime import date, timedelta

from library import Library

HOLD_DAYS = 3


class ExpiringLibrary(Library):
    def __init__(self, copies):
        super().__init__(copies)
        self._held_until = {}

    def give_back(self, copy_id, today):
        fine, holder = super().give_back(copy_id, today)
        if holder:
            self._held_until[copy_id] = today + timedelta(days=HOLD_DAYS)
        return fine, holder

    def borrow(self, copy_id, member, today):
        loan = super().borrow(copy_id, member, today)
        self._held_until.pop(copy_id, None)
        return loan

    def expire_holds(self, today):
        """Run once a day. Pass each stale hold to the next in line."""
        for copy_id, until in list(self._held_until.items()):
            if today <= until:
                continue
            del self._held[copy_id], self._held_until[copy_id]
            queue = self._queue.get(self._title[copy_id])
            if queue:
                self._held[copy_id] = queue.popleft()
                self._held_until[copy_id] = (
                    today + timedelta(days=HOLD_DAYS))


if __name__ == "__main__":
    day = date(2026, 1, 1)
    library = ExpiringLibrary({"H1": "Hamlet"})
    library.borrow("H1", "asha", day)
    library.reserve("Hamlet", "ben")
    library.reserve("Hamlet", "chen")
    library.give_back("H1", day)
    for after in (3, 4, 8):
        library.expire_holds(day + timedelta(days=after))
        print(after, library._held)
