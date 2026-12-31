from threading import Barrier, Lock, Thread


def finish_both(ordered):
    ledger = Lock()
    spool = Lock()
    first_acquired = Barrier(2, timeout=3)
    attempted = Barrier(2, timeout=3)
    completed = []

    def update(first, second):
        with first:
            if not ordered:
                first_acquired.wait()
            got_second = second.acquire(timeout=0.1 if not ordered else 2)
            if got_second:
                try:
                    completed.append("committed")
                finally:
                    second.release()
            if not ordered:
                attempted.wait()

    pairs = [(ledger, spool), (ledger, spool) if ordered else (spool, ledger)]
    workers = [Thread(target=update, args=pair) for pair in pairs]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    return len(completed)


assert finish_both(ordered=False) == 0
assert finish_both(ordered=True) == 2
print("Opposite order: both timed out. Shared order: both completed.")
