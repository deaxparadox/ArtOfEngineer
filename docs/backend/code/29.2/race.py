import threading

seats = {"A1": None}
sold = []                             # every sale that was made


def book_unsafe(buyer, both_checked):
    if seats["A1"] is None:
        both_checked.wait()           # force the unlucky timing
        seats["A1"] = buyer
        sold.append(buyer)


lock = threading.Lock()


def book_safe(buyer):
    with lock:
        if seats["A1"] is None:
            seats["A1"] = buyer
            sold.append(buyer)


def run(target, *extra):
    threads = [threading.Thread(target=target, args=(name, *extra))
               for name in ("asha", "ben")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    run(book_unsafe, threading.Barrier(2))
    print("without a lock, A1 sold to:", sorted(sold))
    seats["A1"] = None
    sold.clear()
    run(book_safe)
    print("with a lock, tickets sold: ", len(sold))
