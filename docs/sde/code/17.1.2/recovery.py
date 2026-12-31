"""Durable worker and reconciliation for the Chapter 14 freight fixture."""
import json
import os
from pathlib import Path
import sys
from time import monotonic, sleep

PRIOR = Path(__file__).resolve().parents[1] / "14.2.1"
sys.path.insert(0, str(PRIOR))

from freight_lab import accept_order, broker_channel, provider_send, transaction


MAX_ATTEMPTS = 3


def event(order_id, span, outcome, started):
    print(json.dumps({"trace": order_id, "span": span, "outcome": outcome,
                      "elapsed_ms": round((monotonic() - started) * 1000, 2)}), flush=True)


def receipt_in(schema, table, key_column, order_id):
    # Callers supply fixed schema table/column pairs, never request values.
    from psycopg2 import sql

    with transaction(schema) as cursor:
        cursor.execute(sql.SQL("SELECT receipt FROM {} WHERE {} = %s").format(
            sql.Identifier(table), sql.Identifier(key_column)), (order_id,))
        row = cursor.fetchone()
    return None if row is None else row[0]


def save_result(schema, order_id, receipt):
    with transaction(schema) as cursor:
        cursor.execute("""
            INSERT INTO results (order_id, receipt) VALUES (%s, %s)
            ON CONFLICT (order_id) DO NOTHING
        """, (order_id, receipt))
        cursor.execute("SELECT receipt FROM results WHERE order_id = %s", (order_id,))
        if cursor.fetchone()[0] != receipt:
            raise ValueError("Receipt mismatch requires review")
        cursor.execute("UPDATE work_attempts SET needs_review = false WHERE order_id = %s",
                       (order_id,))


def reconcile(schema, provider_schema, order_id):
    receipt = receipt_in(provider_schema, "effects", "effect_id", order_id)
    if receipt is None:
        return False
    save_result(schema, order_id, receipt)
    return True


def reserve_attempt(schema, order_id):
    with transaction(schema) as cursor:
        cursor.execute("""
            INSERT INTO work_attempts AS previous (order_id, attempts) VALUES (%s, 1)
            ON CONFLICT (order_id) DO UPDATE SET attempts = previous.attempts + 1
            WHERE previous.attempts < %s AND NOT previous.needs_review
            RETURNING attempts
        """, (order_id, MAX_ATTEMPTS))
        row = cursor.fetchone()
    return None if row is None else row[0]


def hold_for_review(schema, order_id):
    with transaction(schema) as cursor:
        cursor.execute("UPDATE work_attempts SET needs_review = true WHERE order_id = %s",
                       (order_id,))


def rearm_publication(schema, order_id):
    """Explicitly replay the same order and effect identity on the owned queue."""
    with transaction(schema) as cursor:
        cursor.execute("UPDATE outbox SET published = false WHERE order_id = %s", (order_id,))
        return cursor.rowcount == 1


def handle_one(schema, provider_schema, queue, *, transient=False, delay=0,
               stop_after_effect=False):
    started = monotonic()
    with broker_channel(queue) as channel:
        deadline = monotonic() + 5
        while True:
            delivery, _, body = channel.basic_get(queue)
            if delivery is not None:
                break
            if monotonic() >= deadline:
                raise TimeoutError("No delivery before deadline")
            sleep(.01)

        order_id = json.loads(body)["order_id"]
        if receipt_in(schema, "results", "order_id", order_id):
            outcome = "already_ready"
        elif reconcile(schema, provider_schema, order_id):
            outcome = "reconciled"
        else:
            attempt = reserve_attempt(schema, order_id)
            if attempt is None:
                hold_for_review(schema, order_id)
                outcome = "review"
            elif transient:
                if attempt < MAX_ATTEMPTS:
                    # Controlled retry of an explicit pre-effect failure. The
                    # fixture has no timer-based delayed queue or live provider.
                    channel.basic_nack(delivery.delivery_tag, requeue=True)
                    event(order_id, "worker", "retry", started)
                    return "retry"
                hold_for_review(schema, order_id)
                outcome = "review"
            else:
                provider_started = monotonic()
                sleep(delay)
                receipt = provider_send(provider_schema, order_id)
                event(order_id, "provider", "receipt_saved", provider_started)
                if stop_after_effect:
                    os._exit(72)
                save_result(schema, order_id, receipt)
                outcome = "ready"
        channel.basic_ack(delivery.delivery_tag)
        event(order_id, "worker", outcome, started)
        return outcome


if __name__ == "__main__":
    operation, schema, provider_schema, queue = sys.argv[1:]
    if operation == "accept-without-publication":
        accept_order(schema, "alpha", "before-publish", "F-1042")
        os._exit(73)
    if operation == "effect-without-ack":
        handle_one(schema, provider_schema, queue, stop_after_effect=True)
    else:
        raise ValueError(f"Unknown drill {operation}")
