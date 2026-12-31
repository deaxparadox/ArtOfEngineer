import selectors
import socket


def main():
    a_read, a_write = socket.socketpair()
    b_read, b_write = socket.socketpair()
    with a_read, a_write, b_read, b_write, selectors.DefaultSelector() as selector:
        for reader, job in ((a_read, "F-1041"), (b_read, "F-1042")):
            reader.setblocking(False)
            selector.register(reader, selectors.EVENT_READ, job)

        try:
            a_read.recv(32)
        except BlockingIOError:
            pass
        else:
            raise AssertionError("idle reader should have blocked")

        b_write.sendall(b"ready")
        [(key, _)] = selector.select(timeout=2)
        assert key.data == "F-1042" and key.fileobj.recv(32) == b"ready"

        a_write.shutdown(socket.SHUT_WR)
        [(key, _)] = selector.select(timeout=2)
        assert key.data == "F-1041" and key.fileobj.recv(32) == b""
        selector.unregister(key.fileobj)
    print("Idle read would block. F-1042 sent data; F-1041 became readable at EOF.")


if __name__ == "__main__":
    main()
