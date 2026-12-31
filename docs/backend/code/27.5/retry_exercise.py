from scheduler import Scheduler


def with_retries(scheduler, clock, name, action, delays, give_up):
    """Run now; after each failure wait the next delay, then retry."""
    def attempt(remaining):
        def run():
            try:
                action()
            except Exception as error:
                if not remaining:
                    give_up(name, error)
                    return
                scheduler.at(clock() + remaining[0], name,
                             attempt(remaining[1:]))
        return run
    scheduler.at(clock(), name, attempt(list(delays)))


if __name__ == "__main__":
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise OSError("busy")

    now = 0
    s = Scheduler()
    with_retries(s, lambda: now, "sync", flaky, [10, 20, 40], print)
    for now in (0, 500, 510, 600):          # the second run is late
        print(now, s.run_due(now), len(calls), s.next_due())
