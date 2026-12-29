\set ON_ERROR_STOP on
CREATE ROLE guide_fixture_reader NOLOGIN NOSUPERUSER NOBYPASSRLS;
CREATE TEMP TABLE guide_fixture_note (
    tenant text NOT NULL, visit text NOT NULL, marker text NOT NULL,
    PRIMARY KEY (tenant, visit)
);
INSERT INTO guide_fixture_note VALUES
    ('acme', 'visit-17', 'acme-fixture'),
    ('other', 'visit-17', 'other-fixture');
GRANT SELECT ON guide_fixture_note TO guide_fixture_reader;
ALTER TABLE guide_fixture_note ENABLE ROW LEVEL SECURITY;
CREATE POLICY guide_fixture_scope ON guide_fixture_note
    FOR SELECT TO guide_fixture_reader
    USING (tenant = nullif(current_setting('guide.tenant', true), ''));

BEGIN;
SET LOCAL ROLE guide_fixture_reader;
SET LOCAL guide.tenant = 'acme';
DO $$
BEGIN
    IF (SELECT array_agg(marker) FROM guide_fixture_note WHERE visit = 'visit-17')
        IS DISTINCT FROM ARRAY['acme-fixture'] THEN
        RAISE EXCEPTION 'Acme scope did not return exactly its own row';
    END IF;
END
$$;
COMMIT;

BEGIN;
SET LOCAL ROLE guide_fixture_reader;
DO $$
BEGIN
    IF EXISTS (SELECT FROM guide_fixture_note) THEN
        RAISE EXCEPTION 'Prior transaction scope persisted';
    END IF;
END
$$;
SET LOCAL guide.tenant = 'other';
DO $$
BEGIN
    IF (SELECT array_agg(marker) FROM guide_fixture_note WHERE visit = 'visit-17')
        IS DISTINCT FROM ARRAY['other-fixture'] THEN
        RAISE EXCEPTION 'Other scope did not return exactly its own row';
    END IF;
END
$$;
ROLLBACK;

DROP TABLE guide_fixture_note;
DROP ROLE guide_fixture_reader;
\echo row policy passed with a reused connection and an unset scope
