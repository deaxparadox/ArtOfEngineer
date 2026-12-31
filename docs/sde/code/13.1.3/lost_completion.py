from threading import Barrier, Lock, Thread


def count_two_completions(locked):
    completed = 0
    gate = Barrier(2, timeout=3)
    lock = Lock()

    def mark_complete():
        nonlocal completed
        if locked:
            gate.wait()
            with lock:
                previous = completed
                completed = previous + 1
        else:
            previous = completed
            gate.wait()
            completed = previous + 1

    threads = [Thread(target=mark_complete) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return completed


assert count_two_completions(locked=False) == 1
assert count_two_completions(locked=True) == 2
print("Both workers completed. Forced race counted 1; locked update counted 2.")
