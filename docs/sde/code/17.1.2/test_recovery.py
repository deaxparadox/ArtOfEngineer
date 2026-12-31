import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from statistics import median
from subprocess import check_output, run
import sys
from threading import Event
from time import monotonic, sleep
from unittest import main
from unittest.mock import patch
from uuid import uuid4

from recovery import accept_order, broker_channel, event, handle_one, rearm_publication
from recovery import reconcile, transaction

from freight_lab import publish_one
import test_freight_lab as prior


LAB = Path(__file__).resolve().parent


class RecoveryLab(prior.FreightLab):
    def setUp(self):
        super().setUp()
        self.migrate("002_publication.sql")
        self.apply_extension("003_attempts.sql")

    # Inherited tests arrange their own original migration state. This helper
    # suite runs only the new named cases registered at the bottom of this file.
    def apply_extension(self, filename):
        with transaction(self.schema) as cursor:
            cursor.execute((LAB / filename).read_text())

    def create(self, key, invoice="F-1042"):
        return accept_order(self.schema, "alpha", key, invoice)[0]

    def stop_process(self, boundary, expected_code):
        child = run([sys.executable, "-B", str(LAB / "recovery.py"), boundary,
                     self.schema, self.provider, self.queue], capture_output=True,
                    text=True, timeout=15)
        self.assertEqual(child.returncode, expected_code, child.stderr)
        if child.stdout:
            print(child.stdout, end="")

    def test_crash_boundaries_and_replay(self):
        self.stop_process("accept-without-publication", 73)
        [(order_id, published)] = self.query(
            "SELECT order_id::text, published FROM outbox")
        self.assertFalse(published)
        with broker_channel(self.queue) as channel:
            self.assertIsNone(channel.basic_get(self.queue)[0])
        self.assertTrue(publish_one(self.schema, self.queue))
        self.stop_process("effect-without-ack", 72)
        self.assertEqual(self.query("SELECT COUNT(*) FROM results"), [(0,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM effects", schema=self.provider), [(1,)])
        self.assertEqual(handle_one(self.schema, self.provider, self.queue), "reconciled")
        self.assertTrue(rearm_publication(self.schema, order_id))
        self.assertTrue(publish_one(self.schema, self.queue))
        self.assertEqual(handle_one(self.schema, self.provider, self.queue), "already_ready")
        self.assertEqual(self.query("SELECT COUNT(*) FROM calls", schema=self.provider), [(1,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM results"), [(1,)])

    def test_retry_budget_delay_and_review(self):
        recovering = self.create("recovers")
        self.assertTrue(publish_one(self.schema, self.queue))
        self.assertEqual(handle_one(self.schema, self.provider, self.queue, transient=True), "retry")
        started = monotonic()
        self.assertEqual(handle_one(self.schema, self.provider, self.queue, delay=.060), "ready")
        self.assertGreaterEqual(monotonic() - started, .060)
        self.assertEqual(self.query("SELECT attempts, needs_review FROM work_attempts "
                                    "WHERE order_id = %s", recovering), [(2, False)])

        failed = self.create("held")
        self.assertTrue(publish_one(self.schema, self.queue))
        for expected in ("retry", "retry", "review"):
            self.assertEqual(handle_one(self.schema, self.provider, self.queue,
                                        transient=True), expected)
        self.assertEqual(self.query("SELECT attempts, needs_review FROM work_attempts "
                                    "WHERE order_id = %s", failed), [(3, True)])
        self.assertFalse(reconcile(self.schema, self.provider, failed))
        self.assertTrue(rearm_publication(self.schema, failed))
        self.assertTrue(publish_one(self.schema, self.queue))
        self.assertEqual(handle_one(self.schema, self.provider, self.queue), "review")
        self.assertEqual(self.query("SELECT COUNT(*) FROM calls", schema=self.provider), [(1,)])

    def test_schema_change_queues_while_old_client_writes(self):
        old = self.create("before-ddl")
        migration_pid = Queue()
        client_entered = Event()

        def migrate():
            with transaction(self.schema) as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                migration_pid.put(cursor.fetchone()[0])
                cursor.execute((LAB / "004_service_level.sql").read_text())

        with ThreadPoolExecutor(max_workers=2) as pool:
            with prior.fixture_api(self.schema, before_insert=client_entered.set) as url:
                with transaction(self.schema) as cursor:
                    cursor.execute("LOCK TABLE orders IN ROW EXCLUSIVE MODE")
                    change = pool.submit(migrate)
                    pid = migration_pid.get(timeout=3)
                    deadline = monotonic() + 2
                    while self.query("SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s",
                                     pid) != [("Lock",)]:
                        self.assertLess(monotonic(), deadline, "DDL never queued on the table lock")
                        sleep(.01)
                    call = pool.submit(prior.request, url, "/orders", "demo-alpha",
                                       {"key": "during-ddl", "invoice": "F-1043"})
                    self.assertTrue(client_entered.wait(2))
                    self.assertFalse(call.done())
                change.result(timeout=4)
                status, body = call.result(timeout=4)
                self.assertEqual(status, 201)
                new = body["order_id"]
                self.assertEqual(prior.request(url, f"/orders/{new}", "demo-beta"),
                                 (404, {"error": "Not found"}))
                self.assertEqual(prior.request(url, f"/orders/{old}", "demo-alpha"),
                                 (200, {"order_id": old, "invoice": "F-1042"}))
        self.assertEqual(self.query("SELECT service_level FROM orders ORDER BY invoice"),
                         [("standard",), ("standard",)])

    def test_clean_restore_reconciles_snapshot(self):
        ready = self.create("completed")
        self.assertTrue(publish_one(self.schema, self.queue))
        self.assertEqual(handle_one(self.schema, self.provider, self.queue), "ready")
        uncertain = self.create("provider-committed")
        self.assertTrue(publish_one(self.schema, self.queue))
        self.stop_process("effect-without-ack", 72)
        pending = self.create("pending")
        original = self.query("SELECT id::text FROM orders ORDER BY id")
        self.assertEqual(set(original), {(ready,), (uncertain,), (pending,)})

        backup = check_output(["docker", "exec", os.environ["FREIGHT_SOURCE_CONTAINER"],
                               "pg_dump", "-U", "freight", "-d", "freight", "-Fc",
                               "-n", self.schema, "-n", self.provider], timeout=15)
        run(["docker", "exec", "-i", os.environ["FREIGHT_RESTORE_CONTAINER"],
             "pg_restore", "-U", "freight", "-d", "freight", "--exit-on-error", "--no-owner"],
            input=backup, check=True, timeout=15)
        fresh_queue = f"restore_{uuid4().hex}"
        with broker_channel(fresh_queue) as channel:
            self.addCleanup(channel_cleanup, fresh_queue)
            self.assertIsNone(channel.basic_get(fresh_queue)[0])
        with patch.dict(os.environ, {"FREIGHT_TEST_DSN": os.environ["FREIGHT_RESTORE_DSN"]}):
            self.addCleanup(drop_restored_schemas, self.schema, self.provider)
            self.assertEqual(self.query("SELECT id::text FROM orders ORDER BY id"), original)
            self.assertTrue(reconcile(self.schema, self.provider, uncertain))
            self.assertFalse(reconcile(self.schema, self.provider, pending))
            self.assertTrue(publish_one(self.schema, fresh_queue))
            self.assertFalse(publish_one(self.schema, fresh_queue))
            self.assertEqual(handle_one(self.schema, self.provider, fresh_queue), "ready")
            effects = self.query("SELECT effect_id::text, receipt FROM effects ORDER BY effect_id",
                                 schema=self.provider)
            results = self.query("SELECT order_id::text, receipt FROM results ORDER BY order_id")
            self.assertEqual(results, effects)
            self.assertEqual([(order_id,) for order_id, _ in results], original)
            self.assertEqual(self.query("SELECT COUNT(*) FROM calls", schema=self.provider), [(3,)])
            print(json.dumps({"snapshot_orders": len(original), "restored_results": len(results),
                              "lost_snapshot_orders": 0, "duplicate_effects": 0,
                              "archive_bytes": len(backup)}))

    def test_small_http_batch_drains_to_unique_results(self):
        latencies = {}
        count = 12
        batch_start = monotonic()
        with prior.fixture_api(self.schema) as url:
            def submit(index):
                started = monotonic()
                status, body = prior.request(url, "/orders", "demo-alpha",
                                             {"key": f"batch-{index}", "invoice": f"F-{1042+index}"})
                self.assertEqual(status, 201)
                order_id = body["order_id"]
                event(order_id, "http", "accepted", started)
                return order_id, (monotonic() - started) * 1000

            with ThreadPoolExecutor(max_workers=4) as pool:
                for order_id, elapsed in pool.map(submit, range(count)):
                    latencies[order_id] = elapsed
        for _ in range(count):
            self.assertTrue(publish_one(self.schema, self.queue))
            self.assertEqual(handle_one(self.schema, self.provider, self.queue), "ready")
        self.assertEqual(self.query("SELECT COUNT(*) FROM results"), [(count,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM effects", schema=self.provider), [(count,)])
        self.assertEqual(len(latencies), count)
        print(json.dumps({"orders": count, "http_clients": 4, "rejected": 0,
                          "http_median_ms": round(median(latencies.values()), 2),
                          "http_max_ms": round(max(latencies.values()), 2),
                          "wall_s_with_drain": round(monotonic() - batch_start, 3)}))


def channel_cleanup(queue):
    with broker_channel(queue) as channel:
        channel.queue_delete(queue=queue)


def drop_restored_schemas(app, provider):
    with patch.dict(os.environ, {"FREIGHT_TEST_DSN": os.environ["FREIGHT_RESTORE_DSN"]}):
        with transaction(None) as cursor:
            for name in (app, provider):
                cursor.execute(prior.sql.SQL("DROP SCHEMA {} CASCADE").format(
                    prior.sql.Identifier(name)))


if __name__ == "__main__":
    selected = [f"RecoveryLab.{name}" for name in RecoveryLab.__dict__ if name.startswith("test_")]
    main(verbosity=2, defaultTest=selected)
