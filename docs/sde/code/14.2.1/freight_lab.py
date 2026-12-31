"""Local fixture for the freight correctness exercises."""
import json
import os
from contextlib import closing, contextmanager
from time import monotonic, sleep
from uuid import uuid4

import pika
import psycopg2
from psycopg2 import sql


class RequestConflict(ValueError):
    pass


@contextmanager
def transaction(schema):
    with closing(psycopg2.connect(os.environ["FREIGHT_TEST_DSN"], connect_timeout=3)) as db:
        with db, db.cursor() as cursor:
            cursor.execute("SET LOCAL statement_timeout = '5s'")
            if schema:
                cursor.execute(sql.SQL("SET LOCAL search_path = {}").format(sql.Identifier(schema)))
            yield cursor


@contextmanager
def broker_channel(queue):
    parameters = pika.URLParameters(os.environ["FREIGHT_TEST_AMQP"])
    parameters.socket_timeout = 3
    parameters.stack_timeout = 5
    parameters.blocked_connection_timeout = 5
    with pika.BlockingConnection(parameters) as connection:
        channel = connection.channel()
        channel.queue_declare(queue=queue, durable=True)
        yield channel


def accept_order(schema, tenant, request_key, invoice, *, before_insert=None):
    proposed = str(uuid4())
    with transaction(schema) as cursor:
        if before_insert:
            before_insert()
        cursor.execute("""
            INSERT INTO orders (id, tenant, request_key, invoice)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (tenant, request_key) DO NOTHING
            RETURNING id::text
        """, (proposed, tenant, request_key, invoice))
        inserted = cursor.fetchone()
        if inserted:
            cursor.execute("INSERT INTO outbox (order_id) VALUES (%s)", (proposed,))
            return proposed, True
        cursor.execute("""
            SELECT id::text, invoice FROM orders WHERE tenant = %s AND request_key = %s
        """, (tenant, request_key))
        order_id, original_invoice = cursor.fetchone()
        if original_invoice != invoice:
            raise RequestConflict("The key was used for a different invoice")
        return order_id, False


def fetch_order(schema, tenant, order_id):
    with transaction(schema) as cursor:
        cursor.execute("""
            SELECT id::text, invoice FROM orders WHERE tenant = %s AND id = %s
        """, (tenant, order_id))
        row = cursor.fetchone()
    return {"order_id": row[0], "invoice": row[1]} if row else None


def publish_one(schema, queue, *, crash_after_confirm=False):
    with transaction(schema) as cursor:
        cursor.execute("""
            SELECT order_id::text FROM outbox WHERE NOT published
            ORDER BY order_id LIMIT 1 FOR UPDATE
        """)
        row = cursor.fetchone()
        if row is None:
            return False
        order_id, = row
        with broker_channel(queue) as channel:
            channel.confirm_delivery()
            channel.basic_publish(
                exchange="", routing_key=queue, body=json.dumps({"order_id": order_id}),
                properties=pika.BasicProperties(delivery_mode=2, message_id=order_id),
                mandatory=True,
            )
            if crash_after_confirm:
                os._exit(71)
        cursor.execute("UPDATE outbox SET published = true WHERE order_id = %s", (order_id,))
    return True


def provider_send(provider_schema, effect_id):
    # This transaction commits independently of the worker's result.
    with transaction(provider_schema) as cursor:
        cursor.execute("INSERT INTO calls (effect_id) VALUES (%s)", (effect_id,))
        cursor.execute("""
            INSERT INTO effects (effect_id, receipt) VALUES (%s, %s)
            ON CONFLICT (effect_id) DO NOTHING
        """, (effect_id, str(uuid4())))
        cursor.execute("SELECT receipt FROM effects WHERE effect_id = %s", (effect_id,))
        return cursor.fetchone()[0]


def consume_one(schema, provider_schema, queue, *, crash_after_effect=False):
    with broker_channel(queue) as channel:
        deadline = monotonic() + 5
        while True:
            delivery, _, data = channel.basic_get(queue)
            if delivery:
                break
            if monotonic() >= deadline:
                raise TimeoutError("Expected a delivery before the deadline")
            sleep(0.02)
        order_id = json.loads(data)["order_id"]
        receipt = provider_send(provider_schema, order_id)
        if crash_after_effect:
            os._exit(72)
        with transaction(schema) as cursor:
            cursor.execute("""
                INSERT INTO results (order_id, receipt) VALUES (%s, %s)
                ON CONFLICT (order_id) DO NOTHING
            """, (order_id, receipt))
        channel.basic_ack(delivery.delivery_tag)
        return delivery.redelivered


if __name__ == "__main__":
    import sys

    operation, schema, provider_schema, queue = sys.argv[1:]
    if operation == "lose-publish-mark":
        publish_one(schema, queue, crash_after_confirm=True)
    elif operation == "lose-worker-ack":
        consume_one(schema, provider_schema, queue, crash_after_effect=True)
    else:
        raise ValueError(f"Unknown drill {operation}")
