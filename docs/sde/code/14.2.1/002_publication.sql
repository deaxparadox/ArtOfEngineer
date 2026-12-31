ALTER TABLE orders ADD COLUMN route text NOT NULL DEFAULT 'standard';

CREATE TABLE outbox (
    order_id uuid PRIMARY KEY REFERENCES orders(id),
    published boolean NOT NULL DEFAULT false
);

INSERT INTO outbox (order_id) SELECT id FROM orders;

CREATE TABLE results (
    order_id uuid PRIMARY KEY REFERENCES orders(id),
    receipt text NOT NULL
);
