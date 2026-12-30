import queue
import threading
import time


def deliver(name, send):
    for attempt in (1, 2, 3):
        try:
            send(name)
            return True
        except ConnectionError:
            if attempt < 3:
                time.sleep(0.01 * attempt)
    return False


def run(names, send, workers=4):
    jobs = queue.Queue(maxsize=2)
    sent, failed = [], []

    def worker():
        while True:
            try:
                name = jobs.get()
            except queue.ShutDown:
                return
            (sent if deliver(name, send) else failed).append(name)

    crew = [threading.Thread(target=worker) for _ in range(workers)]
    for t in crew:
        t.start()
    for name in names:
        jobs.put(name)
    jobs.shutdown()                      # accept nothing new
    for t in crew:
        t.join()                         # the queue is drained
    return sorted(sent), sorted(failed)


if __name__ == "__main__":
    tries = {}

    def send(name):
        tries[name] = tries.get(name, 0) + 1
        if name == "Ben" or (name == "Cara" and tries[name] < 3):
            raise ConnectionError(name)

    sent, failed = run(["Asha", "Ben", "Cara", "Dev"], send)
    print("sent:  ", sent)
    print("failed:", failed)
