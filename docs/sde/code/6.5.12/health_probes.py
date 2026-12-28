"""Exercise three Guide health endpoints over local HTTP."""
from dataclasses import dataclass
from http import HTTPStatus
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


@dataclass(frozen=True)
class HealthState:
    initialized: bool
    can_enforce_policy: bool
    draining: bool = False


def probe_status(path, health):
    if path == "/livez":
        return HTTPStatus.OK
    if path == "/startupz":
        ready = health.initialized
    elif path == "/readyz":
        ready = health.initialized and health.can_enforce_policy and not health.draining
    else:
        return HTTPStatus.NOT_FOUND
    return HTTPStatus.OK if ready else HTTPStatus.SERVICE_UNAVAILABLE


class ProbeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = probe_status(self.path, self.server.health)
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()


def status_at(port, path):
    connection = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response.status
    finally:
        connection.close()


def main():
    with HTTPServer(("127.0.0.1", 0), ProbeHandler) as server:
        server.health = HealthState(initialized=False, can_enforce_policy=False)
        worker = Thread(target=server.serve_forever)
        worker.start()
        port = server.server_port
        try:
            assert status_at(port, "/startupz") == 503
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/livez") == 200

            server.health = HealthState(initialized=True, can_enforce_policy=True)
            assert status_at(port, "/startupz") == 200
            assert status_at(port, "/readyz") == 200

            server.health = HealthState(initialized=True, can_enforce_policy=False)
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/livez") == 200

            server.health = HealthState(
                initialized=True, can_enforce_policy=True, draining=True
            )
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/startupz") == 200
            assert status_at(port, "/missing") == 404
        finally:
            server.shutdown()
            worker.join()
    print("Startup, readiness, liveness, drain, and unknown path checks passed.")


if __name__ == "__main__":
    main()
