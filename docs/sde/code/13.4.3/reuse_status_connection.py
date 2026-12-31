from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class StatusHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        body = b"processing\n"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


class CountingServer(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), StatusHandler)
        self.accepts = 0

    def get_request(self):
        connection = super().get_request()
        self.accepts += 1
        return connection


def read_status(connection):
    connection.request("GET", "/jobs/F-1042")
    response = connection.getresponse()
    assert response.status == 200 and response.read() == b"processing\n"


with CountingServer() as server:
    worker = Thread(target=server.serve_forever)
    worker.start()
    port = server.server_port
    try:
        for _ in range(2):
            connection = HTTPConnection("127.0.0.1", port, timeout=2)
            try:
                read_status(connection)
            finally:
                connection.close()
        assert server.accepts == 2

        connection = HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            read_status(connection)
            read_status(connection)
        finally:
            connection.close()
        assert server.accepts == 3
    finally:
        server.shutdown()
        worker.join()

print("Two separate clients opened two connections. Two reused requests opened one.")
