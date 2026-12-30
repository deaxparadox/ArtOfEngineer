import faulthandler
import sys
import threading


def swap(first, second, meet):
    with first:
        meet.wait()
        with second:                  # never returns
            pass


if __name__ == "__main__":
    a, b = threading.Lock(), threading.Lock()
    meet = threading.Barrier(2)
    for args in ((a, b, meet), (b, a, meet)):
        threading.Thread(target=swap, args=args, daemon=True).start()
    faulthandler.dump_traceback_later(1, file=sys.stdout, exit=True)
    threading.Event().wait()          # the main thread waits too
