import threading

_commit = threading.Lock()
_clock = 0                                # counts committed writes


class TVar:
    def __init__(self, value):
        self.value, self.version = value, 0


class Conflict(BaseException):
    """Not an Exception, so `except Exception` cannot swallow it."""


class Transaction:
    def __init__(self):
        self.began = _clock
        self.reads, self.writes = set(), {}

    def read(self, var):
        if var in self.writes:
            return self.writes[var]
        with _commit:
            value, version = var.value, var.version
        if version > self.began:          # changed since we started
            raise Conflict
        self.reads.add(var)
        return value

    def write(self, var, value):
        self.writes[var] = value          # private until commit

    def commit(self):
        global _clock
        with _commit:
            if any(v.version > self.began for v in self.reads):
                raise Conflict
            if self.writes:
                _clock += 1
            for var, value in self.writes.items():
                var.value, var.version = value, _clock


def atomically(action):
    """Run action(tx) until it commits without a conflict."""
    while True:
        tx = Transaction()
        try:
            result = action(tx)
            tx.commit()
            return result
        except Conflict:
            continue
