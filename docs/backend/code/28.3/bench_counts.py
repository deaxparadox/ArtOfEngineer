import resource
import threading
import time


def switches(work):
    before = resource.getrusage(resource.RUSAGE_SELF)
    work()
    after = resource.getrusage(resource.RUSAGE_SELF)
    return (after.ru_nvcsw - before.ru_nvcsw,
            after.ru_nivcsw - before.ru_nivcsw)


def sleeps():
    for _ in range(200):
        time.sleep(0.001)


def computes():
    deadline = time.process_time() + 1
    while time.process_time() < deadline:
        pass


def contends():
    """Four computing threads for one second, all wanting the GIL."""
    deadline = time.monotonic() + 1

    def spin():
        while time.monotonic() < deadline:
            pass

    threads = [threading.Thread(target=spin) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    for work in (sleeps, computes, contends):
        gave_up, pushed_off = switches(work)
        print(f"{work.__name__:9} voluntary {gave_up:4}  "
              f"involuntary {pushed_off:4}")
