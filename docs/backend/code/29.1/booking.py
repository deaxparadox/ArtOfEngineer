import socket

from miniloop import MiniLoop

loop = MiniLoop()
seats = {"A1": None, "A2": None}


def book(buyer, seat, reply_after):
    if seats[seat] is not None:
        print(f"{buyer}: {seat} is taken")
        return
    seats[seat] = f"held for {buyer}"
    ours, network = socket.socketpair()
    ours.setblocking(False)

    def finish(outcome):
        loop.remove_reader(ours)
        ours.close()
        seats[seat] = buyer if outcome == "approved" else None
        print(f"{buyer}: {seat} {outcome}")

    def on_reply():
        finish(ours.recv(100).decode())

    def on_deadline():
        if ours.fileno() != -1:           # still waiting
            finish("timed out")
        network.close()

    def answer():                         # plays the card network
        network.send(b"approved")

    loop.add_reader(ours, on_reply)
    loop.call_later(0.3, on_deadline)
    if reply_after is not None:
        loop.call_later(reply_after, answer)


if __name__ == "__main__":
    loop.call_soon(book, "asha", "A1", 0.2)
    loop.call_soon(book, "ben", "A1", 0.1)
    loop.call_soon(book, "chen", "A2", None)    # no reply ever comes
    loop.run()
    print(seats)
