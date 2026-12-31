class FixedWindow:
    def __init__(self, limit, seconds):
        self.limit, self.seconds = limit, seconds
        self.window, self.count = None, 0

    def allow(self, now):
        window = now // self.seconds
        if window != self.window:
            self.window, self.count = window, 0
        if self.count == self.limit:
            return False
        self.count += 1
        return True


if __name__ == "__main__":
    limiter = FixedWindow(limit=3, seconds=60)
    times = [58, 59, 59, 60, 60, 61]
    print([limiter.allow(t) for t in times])
