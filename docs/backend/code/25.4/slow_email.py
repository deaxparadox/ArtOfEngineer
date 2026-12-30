import queue
import threading
import time


def send_email(name):
    time.sleep(0.2)                      # a pretend mail server


def book_and_send(name):
    send_email(name)
    return "booked"


outbox = queue.Queue()


def book_and_queue(name):
    outbox.put(name)
    return "booked"


def mailer():
    while True:
        name = outbox.get()              # sleeps until there is work
        send_email(name)
        outbox.task_done()


def timed(call):
    start = time.perf_counter()
    call("Asha")
    return time.perf_counter() - start


if __name__ == "__main__":
    threading.Thread(target=mailer, daemon=True).start()
    print(f"send inside the request: {timed(book_and_send):.2f} s")
    print(f"put on a queue:          {timed(book_and_queue):.2f} s")
    outbox.join()                        # wait until it was sent
