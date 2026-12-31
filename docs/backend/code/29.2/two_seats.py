import threading

locks = {"A1": threading.Lock(), "A2": threading.Lock()}


def grab(wanted, both_hold_one, result, name):
    first, second = wanted
    with locks[first]:
        both_hold_one.wait()
        if locks[second].acquire(timeout=0.2):   # give up, do not hang
            locks[second].release()
            result[name] = "got both"
        else:
            result[name] = f"stuck waiting for {second}"
        both_hold_one.wait()                     # both report first


def take_in_order(wanted, result, name):
    first, second = sorted(wanted)
    with locks[first], locks[second]:
        result[name] = "got both"


def run(target, extra=()):
    result = {}
    threads = [
        threading.Thread(target=target,
                         args=(wanted, *extra, result, name))
        for name, wanted in [("asha", ("A1", "A2")),
                             ("ben", ("A2", "A1"))]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return dict(sorted(result.items()))


if __name__ == "__main__":
    print(run(grab, (threading.Barrier(2),)))
    print(run(take_in_order))
