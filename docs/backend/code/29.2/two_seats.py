import threading

locks = {"A1": threading.Lock(), "A2": threading.Lock()}


def pause(meet):
    """Wait for the other thread, if it can get here at all."""
    try:
        meet.wait(timeout=0.2)
    except threading.BrokenBarrierError:
        pass


def grab(wanted, meet, result, name):
    first, second = wanted
    with locks[first]:
        pause(meet)                          # both hold one, if possible
        if locks[second].acquire(timeout=0.5):   # give up, do not hang
            locks[second].release()
            result[name] = "got both"
        else:
            result[name] = f"stuck waiting for {second}"
        pause(meet)                          # both report first


def run(order):
    meet, result = threading.Barrier(2), {}
    threads = [
        threading.Thread(target=grab,
                         args=(order(wanted), meet, result, name))
        for name, wanted in [("asha", ["A1", "A2"]),
                             ("ben", ["A2", "A1"])]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return dict(sorted(result.items()))


if __name__ == "__main__":
    print(run(list))                         # as each buyer named them
    print(run(sorted))                       # one agreed order
