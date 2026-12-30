import sys
import threading

from unsafe_booking import SeatMap

TRIALS = 2_000
doubles = 0
for _ in range(TRIALS):
    seats = SeatMap()
    go = threading.Barrier(2)
    wins = []

    def buy(name):
        go.wait()
        if seats.book("A7", name):
            wins.append(name)

    threads = [threading.Thread(target=buy, args=(n,))
               for n in ("Asha", "Ben")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    doubles += len(wins) == 2

gil = getattr(sys, "_is_gil_enabled", lambda: True)()
print(f"GIL {'on' if gil else 'off'}: {doubles} double sales "
      f"in {TRIALS} trials")
