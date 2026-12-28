BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TEMP TABLE passage (
    id text PRIMARY KEY,
    tenant text NOT NULL,
    site text NOT NULL,
    active boolean NOT NULL,
    embedding vector(3) NOT NULL
);

INSERT INTO passage (id, tenant, site, active, embedding) VALUES
    ('C42', 'acme', 'site-a', true, '[0.6,0.8,0]'),
    ('W9', 'acme', 'site-a', true, '[0.8,0.6,0]'),
    ('W8', 'acme', 'site-a', false, '[1,0,0]'),
    ('OTHER-W9', 'other', 'site-a', true, '[1,0,0]');

CREATE TEMP VIEW guide_ranked AS
SELECT id, embedding <=> '[1,0,0]'::vector AS distance
FROM passage
WHERE tenant = 'acme' AND site = 'site-a' AND active
ORDER BY embedding <=> '[1,0,0]'::vector, id
LIMIT 2;

SELECT id, round((1 - distance)::numeric, 3) AS cosine_similarity
FROM guide_ranked
ORDER BY distance, id;

DO $$
DECLARE
    actual text[];
BEGIN
    SELECT array_agg(id ORDER BY distance, id) INTO actual FROM guide_ranked;
    IF actual IS DISTINCT FROM ARRAY['W9', 'C42']::text[] THEN
        RAISE EXCEPTION 'unexpected result: %', actual;
    END IF;
END;
$$;

ROLLBACK;
