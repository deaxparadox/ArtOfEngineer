import queue
import threading


def send(name):
    if name == "Ben":
        raise ValueError("bad address")


def run(names, careful):
    jobs = queue.Queue(maxsize=10)
    sent, failed = [], []

    def worker():
        while True:
            try:
                name = jobs.get()
            except queue.ShutDown:       # closed and empty
                return
            try:
                send(name)
                sent.append(name)
            except ValueError:
                if not careful:
                    raise                # the worker dies here
                failed.append(name)

    thread = threading.Thread(target=worker)
    thread.start()
    for name in names:
        jobs.put(name)
    jobs.shutdown()                      # no more work (3.13+)
    thread.join()
    return sent, failed, jobs.qsize()


def full_line():
    jobs = queue.Queue(maxsize=2)
    jobs.put("Asha")
    jobs.put("Ben")
    try:
        jobs.put("Cara", timeout=0.1)    # nobody is consuming
    except queue.Full:
        return "Full: the producer has to slow down or refuse"


if __name__ == "__main__":
    threading.excepthook = lambda args: print(
        "worker died:", args.exc_value)
    for careful in (False, True):
        sent, failed, left = run(["Asha", "Ben", "Cara"], careful)
        print(f"sent={sent} failed={failed} stranded={left}")
    print(full_line())
