CREATE TABLE orders (
    id uuid PRIMARY KEY,
    tenant text NOT NULL,
    request_key text NOT NULL,
    invoice text NOT NULL CHECK (invoice <> ''),
    UNIQUE (tenant, request_key)
);
