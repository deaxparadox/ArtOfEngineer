from scheduler import Scheduler


def broken():
    raise RuntimeError("printer offline")


s = Scheduler()
report = s.at(60, "report", broken)
s.at(5, "reminder", lambda: None)
tick = s.at(10, "heartbeat", lambda: None, every=10)
print(s.run_due(10))
print(s.run_due(65))
print(report.error)
s.cancel(tick)
print(s.run_due(1000), s.next_due())
