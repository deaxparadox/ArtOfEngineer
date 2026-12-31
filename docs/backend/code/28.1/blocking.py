import selectors
import socket
import threading


def blocking_and_not():
    ours, network = socket.socketpair()
    ours.setblocking(False)
    try:
        ours.recv(100)                       # nothing has arrived yet
    except BlockingIOError:
        print("nothing yet, and we were not made to wait")
    network.send(b"approved")
    print(ours.recv(100))
    ours.close()
    network.close()


def wait_for_many():
    selector = selectors.DefaultSelector()
    networks = {}
    for name in ["asha", "ben", "chen"]:
        ours, theirs = socket.socketpair()
        ours.setblocking(False)
        selector.register(ours, selectors.EVENT_READ, name)
        networks[name] = theirs
    for name, delay in [("asha", 0.2), ("ben", 0.3), ("chen", 0.1)]:
        threading.Timer(delay, networks[name].send, [b"approved"]).start()
    while selector.get_map():                # someone still waiting
        for key, _ in selector.select():     # sleep until one is ready
            print(key.data, key.fileobj.recv(100).decode())
            selector.unregister(key.fileobj)
            key.fileobj.close()
    for theirs in networks.values():
        theirs.close()
    selector.close()


if __name__ == "__main__":
    blocking_and_not()
    wait_for_many()
