from contextlib import closing
from dataclasses import dataclass
import sqlite3


@dataclass(frozen=True)
class Order:
    order_id: str
    invoice: str


def seed(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE orders (
                tenant TEXT NOT NULL,
                id TEXT NOT NULL,
                invoice TEXT NOT NULL,
                PRIMARY KEY (tenant, id)
            );
            CREATE TABLE results (
                tenant TEXT NOT NULL,
                order_id TEXT NOT NULL,
                PRIMARY KEY (tenant, order_id),
                FOREIGN KEY (tenant, order_id) REFERENCES orders (tenant, id)
            );
            INSERT INTO orders VALUES
                ('acme', 'ord-1', 'F-1042'),
                ('acme', 'ord-2', 'F-1043'),
                ('beacon', 'ord-1', 'F-8042'),
                ('beacon', 'ord-3', 'F-8043');
            INSERT INTO results VALUES ('acme', 'ord-1'), ('beacon', 'ord-3');
        """)


def read_order(path, tenant, order_id):
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("""
            SELECT id, invoice FROM orders WHERE tenant = ? AND id = ?
        """, (tenant, order_id)).fetchone()
    return Order(*row) if row is not None else None
