import json
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Barrier, Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

from psycopg2 import errors, sql

from freight_lab import (
    RequestConflict, accept_order, broker_channel, consume_one, fetch_order,
    publish_one, transaction,
)

LAB = Path(__file__).resolve().parent
IDENTITIES = {"Bearer demo-alpha": "alpha", "Bearer demo-beta": "beta"}


@contextmanager
def fixture_api(schema, before_insert=None):
    class Orders(BaseHTTPRequestHandler):
        def send_json(self, code, payload):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            tenant = IDENTITIES.get(self.headers.get("Authorization"))
            if tenant is None:
                return self.send_json(401, {"error": "Authentication required"})
            if self.path != "/orders":
                return self.send_json(404, {"error": "Not found"})
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                order_id, created = accept_order(
                    schema, tenant, body["key"], body["invoice"], before_insert=before_insert,
                )
            except RequestConflict:
                return self.send_json(409, {"error": "Key conflict"})
            self.send_json(201 if created else 200, {"order_id": order_id})

        def do_GET(self):
            tenant = IDENTITIES.get(self.headers.get("Authorization"))
            if tenant is None:
                return self.send_json(401, {"error": "Authentication required"})
            try:
                prefix, order_id = self.path.rsplit("/", 1)
                order_id = str(UUID(order_id))
            except ValueError:
                return self.send_json(404, {"error": "Not found"})
            order = fetch_order(schema, tenant, order_id) if prefix == "/orders" else None
            self.send_json(200, order) if order else self.send_json(404, {"error": "Not found"})

        def log_message(self, format, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Orders) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def request(url, path, token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    try:
        response = urlopen(Request(url + path, data=data, headers=headers), timeout=8)
    except HTTPError as error:
        response = error
    with response:
        return response.code, json.load(response)


class FreightLab(unittest.TestCase):
    def setUp(self):
        self.schema = "freight_" + uuid4().hex
        self.provider = self.schema + "_provider"
        self.queue = self.schema
        with transaction(None) as cursor:
            for name in (self.schema, self.provider):
                cursor.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(name)))
        self.addCleanup(self.drop_schemas)
        self.migrate("001_orders.sql")
        with transaction(self.provider) as cursor:
            cursor.execute("CREATE TABLE calls (effect_id uuid NOT NULL)")
            cursor.execute("CREATE TABLE effects (effect_id uuid PRIMARY KEY, receipt text)")
        self.addCleanup(self.delete_queue)

    def drop_schemas(self):
        with transaction(None) as cursor:
            for name in (self.schema, self.provider):
                cursor.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(name)))

    def delete_queue(self):
        with broker_channel(self.queue) as channel:
            channel.queue_delete(queue=self.queue)

    def migrate(self, filename):
        with transaction(self.schema) as cursor:
            cursor.execute((LAB / filename).read_text())

    def query(self, statement, *values, schema=None):
        with transaction(schema or self.schema) as cursor:
            cursor.execute(statement, values)
            return cursor.fetchall()

    def crash(self, marker, status):
        result = subprocess.run(
            [sys.executable, "-B", str(LAB / "freight_lab.py"), marker,
             self.schema, self.provider, self.queue],
            timeout=12, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, status, result.stderr)

    def test_upgrade_and_failed_transaction(self):
        order_id = str(uuid4())
        with transaction(self.schema) as cursor:
            cursor.execute("INSERT INTO orders VALUES (%s, 'alpha', 'arrival-1', 'F-1042')",
                           (order_id,))
        self.migrate("002_publication.sql")
        self.assertEqual(self.query("SELECT route FROM orders"), [("standard",)])
        self.assertEqual(self.query("SELECT order_id::text, published FROM outbox"),
                         [(order_id, False)])

        with self.assertRaises(errors.CheckViolation):
            with transaction(self.schema) as cursor:
                cursor.execute("UPDATE orders SET route = 'largest'")
                cursor.execute("UPDATE orders SET invoice = ''")
        self.assertEqual(self.query("SELECT route, invoice FROM orders"), [("standard", "F-1042")])

        with self.assertRaises(errors.UniqueViolation):
            with transaction(self.schema) as cursor:
                cursor.execute("""
                    INSERT INTO orders (id, tenant, request_key, invoice)
                    VALUES (%s, 'alpha', 'arrival-1', 'F-1042')
                """, (str(uuid4()),))
        self.assertEqual(self.query("SELECT COUNT(*) FROM orders"), [(1,)])

    def test_two_concurrent_http_retries_commit_one_order(self):
        self.migrate("002_publication.sql")
        ready = Barrier(2, timeout=4)
        with fixture_api(self.schema, before_insert=ready.wait) as url:
            def submit(_):
                return request(url, "/orders", "demo-alpha", {"key": "arrival-1", "invoice": "F-1042"})

            with ThreadPoolExecutor(max_workers=2) as pool:
                a, b = pool.map(submit, (1, 2))
        self.assertCountEqual([a[0], b[0]], [200, 201])
        self.assertEqual(a[1], b[1])
        order_id = a[1]["order_id"]
        self.assertEqual(self.query("SELECT id::text, invoice FROM orders"), [(order_id, "F-1042")])
        self.assertEqual(self.query("SELECT order_id::text, published FROM outbox"),
                         [(order_id, False)])
        with fixture_api(self.schema) as url:
            self.assertEqual(
                request(url, "/orders", "demo-alpha", {"key": "arrival-1", "invoice": "F-9999"}),
                (409, {"error": "Key conflict"}),
            )
        self.assertEqual(self.query("SELECT invoice FROM orders"), [("F-1042",)])

    def test_outbox_failure_rolls_back_acceptance(self):
        self.migrate("002_publication.sql")
        with transaction(self.schema) as cursor:
            cursor.execute("ALTER TABLE outbox ADD CONSTRAINT fixture_reject CHECK (false)")
        with self.assertRaises(errors.CheckViolation):
            accept_order(self.schema, "alpha", "arrival-rollback", "F-1042")
        self.assertEqual(self.query("SELECT COUNT(*) FROM orders"), [(0,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM outbox"), [(0,)])

    def test_authorized_read_matrix(self):
        self.migrate("002_publication.sql")
        a, _ = accept_order(self.schema, "alpha", "arrival-1", "F-1042")
        b, _ = accept_order(self.schema, "beta", "arrival-1", "F-8042")
        with fixture_api(self.schema) as url:
            for actor, order, expected, invoice in (
                ("demo-alpha", a, 200, "F-1042"), ("demo-alpha", b, 404, None),
                ("demo-beta", b, 200, "F-8042"), ("demo-beta", a, 404, None),
                (None, a, 401, None), (None, b, 401, None),
            ):
                with self.subTest(actor=actor, order=order):
                    status, body = request(url, f"/orders/{order}", actor)
                    self.assertEqual(status, expected)
                    if expected == 200:
                        self.assertEqual(body, {"order_id": order, "invoice": invoice})
                    else:
                        error = "Not found" if expected == 404 else "Authentication required"
                        self.assertEqual(body, {"error": error})

    def test_recovery_across_publish_and_external_effect_crashes(self):
        self.migrate("002_publication.sql")
        order_id, _ = accept_order(self.schema, "alpha", "arrival-2", "F-1042")
        self.assertEqual(self.query("SELECT published FROM outbox"), [(False,)])
        self.crash("lose-publish-mark", 71)
        self.assertEqual(self.query("SELECT published FROM outbox"), [(False,)])
        self.assertTrue(publish_one(self.schema, self.queue))
        self.assertFalse(publish_one(self.schema, self.queue))
        with broker_channel(self.queue) as channel:
            self.assertEqual(channel.queue_declare(self.queue, passive=True).method.message_count, 2)

        self.crash("lose-worker-ack", 72)
        self.assertEqual(self.query("SELECT COUNT(*) FROM results"), [(0,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM effects", schema=self.provider), [(1,)])
        redeliveries = [consume_one(self.schema, self.provider, self.queue) for _ in range(2)]
        self.assertIn(True, redeliveries)
        self.assertEqual(self.query("SELECT COUNT(*) FROM calls", schema=self.provider), [(3,)])
        effects = self.query("SELECT effect_id::text, receipt FROM effects", schema=self.provider)
        self.assertEqual(len(effects), 1)
        self.assertEqual(effects, self.query("SELECT order_id::text, receipt FROM results"))
        self.assertEqual(effects[0][0], order_id)
        with broker_channel(self.queue) as channel:
            self.assertIsNone(channel.basic_get(self.queue)[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
