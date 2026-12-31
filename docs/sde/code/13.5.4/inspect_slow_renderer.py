import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread


class Renderer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.received.set()
        self.server.release.wait(timeout=4)
        # The driver releases this synthetic dependency after curl times out.


with HTTPServer(("127.0.0.1", 0), Renderer) as server:
    server.received = Event()
    server.release = Event()
    server.timeout = 3
    listener = Thread(target=server.handle_request)
    listener.start()
    try:
        result = subprocess.run([
            "curl", "--noproxy", "*", "-sS", "--connect-timeout", "0.25",
            "--max-time", "0.60", "-o", "/dev/null", "-w",
            "%{http_code} %{time_connect} %{time_starttransfer} %{time_total}",
            f"http://127.0.0.1:{server.server_port}/render/F-1042",
        ], text=True, capture_output=True, timeout=3)
        assert server.received.is_set(), "renderer never received the request"
        code, connected, first_byte, total = result.stdout.split()
        assert (result.returncode, code) == (28, "000")
        assert float(first_byte) == 0
        print(f"renderer received request; curl exit 28, connect={connected}s, "
              f"no response byte, total={total}s")
    finally:
        server.release.set()
        listener.join(timeout=5)
