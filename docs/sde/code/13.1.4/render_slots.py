from threading import BoundedSemaphore, Event, Thread


def main():
    slots = BoundedSemaphore(2)
    admitted = [Event(), Event()]
    release = Event()

    def render(entered):
        with slots:
            entered.set()
            if not release.wait(timeout=5):
                raise TimeoutError("driver did not release the synthetic job")

    workers = [Thread(target=render, args=(event,)) for event in admitted]
    for worker in workers:
        worker.start()
    try:
        assert all(event.wait(timeout=2) for event in admitted)
        assert not slots.acquire(blocking=False)
        print("Both render permits in use; an extra admission failed immediately.")
    finally:
        release.set()
        for worker in workers:
            worker.join()

    assert slots.acquire(blocking=False)
    slots.release()
    print("A permit became available after the workers left.")


if __name__ == "__main__":
    main()
