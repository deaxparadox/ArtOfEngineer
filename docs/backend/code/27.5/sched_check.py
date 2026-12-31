import sched
import threading
import time

s = sched.scheduler(time.monotonic, time.sleep)
start, ran = time.monotonic(), []


def note(name):
    ran.append((name, round(time.monotonic() - start, 1)))


s.enter(0.4, 1, note, ("first",))
threading.Timer(0.1, s.enter, (0.1, 1, note, ("added later",))).start()
s.run()
print(ran)
