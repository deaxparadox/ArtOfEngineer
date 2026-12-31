import select
import signal
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


def worker():
    draining = False

    def terminate(signum, frame):
        nonlocal draining
        draining = True

    class StatusHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            print("received F-1042", flush=True)
            if sys.stdin.readline().strip() != "finish":
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"processed F-1042\n")
            print("drained" if draining else "completed", flush=True)

    signal.signal(signal.SIGTERM, terminate)
    with HTTPServer(("127.0.0.1", 0), StatusHandler) as server:
        print(server.server_port, flush=True)
        server.timeout = 6
        server.handle_request()


def read_marker(process):
    readable, _, _ = select.select([process.stdout], [], [], 5)
    assert readable, "server did not publish the expected marker"
    return process.stdout.readline().strip()


def attempt(graceful):
    with subprocess.Popen(
        [sys.executable, "-B", __file__, "serve"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    ) as service:
        try:
            port = int(read_marker(service))
            with subprocess.Popen(
                ["curl", "--noproxy", "*", "-fsS", "--max-time", "5",
                 f"http://127.0.0.1:{port}/jobs/F-1042"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            ) as client:
                assert read_marker(service) == "received F-1042"
                if graceful:
                    service.terminate()
                    log, _ = service.communicate("finish\n", timeout=4)
                    assert log.strip() == "drained" and service.returncode == 0
                else:
                    service.kill()
                    assert service.wait(timeout=4) == -signal.SIGKILL
                body, error = client.communicate(timeout=6)
                if graceful:
                    assert client.returncode == 0 and body == "processed F-1042\n"
                else:
                    assert client.returncode in (52, 56) and not body, error
        finally:
            if service.poll() is None:
                service.kill()


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        worker()
    else:
        attempt(graceful=True)
        attempt(graceful=False)
        print("SIGTERM finished the in-flight response. SIGKILL returned no HTTP reply.")
