from collections import deque
from dataclasses import dataclass
from datetime import date, timedelta

LOAN_DAYS = 14
MAX_LOANS = 3
FINE_PER_DAY = 5


class Refused(Exception):
    pass


@dataclass(frozen=True)
class Loan:
    copy_id: str
    member: str
    due: date


class Library:
    def __init__(self, copies):
        """copies: {"H1": "Hamlet", "H2": "Hamlet", ...}"""
        self._title = dict(copies)
        self._loans = {}     # copy id -> Loan
        self._held = {}      # copy id -> member it is kept for
        self._queue = {}     # title -> members waiting, oldest first

    def loans_of(self, member):
        return [l for l in self._loans.values() if l.member == member]

    def borrow(self, copy_id, member, today):
        if copy_id not in self._title:
            raise Refused(f"no copy {copy_id}")
        if copy_id in self._loans:
            raise Refused(f"{copy_id} is already out")
        if self._held.get(copy_id, member) != member:
            raise Refused(f"{copy_id} is held for someone else")
        for other, holder in self._held.items():
            if (holder == member and other != copy_id
                    and self._title[other] == self._title[copy_id]):
                raise Refused(f"collect {other}, it is held for you")
        current = self.loans_of(member)
        if len(current) >= MAX_LOANS:
            raise Refused(f"{member} has {MAX_LOANS} loans")
        if any(l.due < today for l in current):
            raise Refused(f"{member} has an overdue loan")
        self._held.pop(copy_id, None)
        loan = Loan(copy_id, member, today + timedelta(days=LOAN_DAYS))
        self._loans[copy_id] = loan
        return loan

    def reserve(self, title, member):
        """Join the queue for a title with no copy free."""
        copies = [c for c, t in self._title.items() if t == title]
        if not copies:
            raise Refused(f"no book called {title}")
        mine = {l.copy_id for l in self.loans_of(member)}
        mine |= {c for c, holder in self._held.items() if holder == member}
        if mine & set(copies):
            raise Refused(f"{member} already has {title}")
        if any(c not in self._loans and c not in self._held
               for c in copies):
            raise Refused(f"{title} is on the shelf")
        queue = self._queue.setdefault(title, deque())
        if member in queue:
            raise Refused(f"{member} is already waiting")
        queue.append(member)

    def give_back(self, copy_id, today):
        """Return (fine, member the copy is now held for or None)."""
        loan = self._loans.pop(copy_id, None)
        if loan is None:
            raise Refused(f"{copy_id} is not out")
        fine = max(0, (today - loan.due).days) * FINE_PER_DAY
        queue = self._queue.get(self._title[copy_id])
        if not queue:
            return fine, None
        self._held[copy_id] = queue.popleft()
        return fine, self._held[copy_id]
