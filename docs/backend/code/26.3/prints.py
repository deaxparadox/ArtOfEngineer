import threading


def book(name):
    print("booking started")
    print("charging card")
    if name == "Ben":
        print("payment failed")


if __name__ == "__main__":
    for name in ("Asha", "Ben"):
        t = threading.Thread(target=book, args=(name,))
        t.start()
        t.join()
