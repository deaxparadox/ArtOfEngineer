\set ON_ERROR_STOP on

CREATE TEMP TABLE invoice_status (
    tenant text NOT NULL,
    invoice text NOT NULL,
    status text NOT NULL
);

INSERT INTO invoice_status
SELECT CASE WHEN n % 20 = 2 THEN 'alpha' ELSE 'beta' END,
       'F-' || n::text,
       'ready'
FROM generate_series(1, 60000) AS seed(n);

ANALYZE invoice_status;

EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT status FROM invoice_status
WHERE tenant = 'alpha' AND invoice = 'F-1042';

CREATE INDEX invoice_status_lookup ON invoice_status (tenant, invoice);
ANALYZE invoice_status;

EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)
SELECT status FROM invoice_status
WHERE tenant = 'alpha' AND invoice = 'F-1042';
