import threading

from runner import Runner
from scheduler import Scheduler

done = threading.Event()
order = []
runner = Runner(Scheduler())
runner.after(60, "report", lambda: order.append("report"))
runner.after(0.01, "reminder",
             lambda: (order.append("reminder"), done.set()))
done.wait(timeout=5)
runner.stop()
print(order)
