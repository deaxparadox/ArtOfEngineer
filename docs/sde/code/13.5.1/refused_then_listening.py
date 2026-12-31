import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


class Ready(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ready\n")


def curl(port):
    return subprocess.run(
        ["curl", "--noproxy", "*", "-fsS", "--max-time", "2", f"http://127.0.0.1:{port}/ready"],
        text=True, capture_output=True, timeout=4,
    )


def listener(port):
    return subprocess.check_output(["ss", "-Hltn", f"sport = :{port}"], text=True)


with HTTPServer(("127.0.0.1", 0), Ready, bind_and_activate=False) as server:
    server.server_bind()
    port = server.server_port
    assert listener(port) == ""
    failure = curl(port)
    assert failure.returncode == 7, failure.stderr
    server.server_activate()
    assert f"127.0.0.1:{port}" in listener(port)
    server.timeout = 3
    worker = Thread(target=server.handle_request)
    worker.start()
    try:
        recovered = curl(port)
        assert recovered.returncode == 0 and recovered.stdout == "ready\n"
    finally:
        worker.join(timeout=4)
print("No listener: curl exit 7. Same address after listen: HTTP 200 ready.")
