from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

from freight.api import create_app
from freight.store import seed


class QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def fixture(app):
    with make_server("127.0.0.1", 0, app, handler_class=QuietHandler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def request(base, route, tenant="acme"):
    headers = {"Authorization": f"Bearer lab-{tenant}"} if tenant else {}
    try:
        response = urlopen(Request(base + route, headers=headers), timeout=3)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


class OrderReadTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = Path(folder) / "orders.db"
        seed(self.path)
        self.base = self.enterContext(fixture(create_app(self.path)))

    def test_summary_fields(self):
        self.assertEqual(request(self.base, "/orders/ord-1"),
                         (200, {"order_id": "ord-1", "invoice": "F-1042"}))

    def test_unknown_include(self):
        self.assertEqual(request(self.base, "/orders/ord-1?include=detail"),
                         (400, {"error": "Unsupported include"}))

    def test_tenant_scope(self):
        self.assertEqual(request(self.base, "/orders/ord-1", "beacon"),
                         (200, {"order_id": "ord-1", "invoice": "F-8042"}))
        self.assertEqual(request(self.base, "/orders/ord-3"),
                         (404, {"error": "Not found"}))
        self.assertEqual(request(self.base, "/orders/ord-1", None),
                         (401, {"error": "Authentication required"}))


if __name__ == "__main__":
    unittest.main()
