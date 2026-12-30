DROP TABLE IF EXISTS seats;
CREATE TABLE seats (
    seat       text PRIMARY KEY,
    owner      text,
    held_until timestamptz
);
INSERT INTO seats (seat) VALUES ('A7');

-- take a hold: Asha gets it, Ben does not
UPDATE seats
SET owner = 'asha-1', held_until = now() + interval '10 minutes'
WHERE seat = 'A7'
  AND (owner IS NULL OR held_until < now());
UPDATE seats
SET owner = 'ben-1', held_until = now() + interval '10 minutes'
WHERE seat = 'A7'
  AND (owner IS NULL OR held_until < now());

-- strict confirm, then the same confirm retried
UPDATE seats SET held_until = NULL
WHERE seat = 'A7' AND owner = 'asha-1'
  AND (held_until IS NULL OR held_until >= now());
UPDATE seats SET held_until = NULL
WHERE seat = 'A7' AND owner = 'asha-1'
  AND (held_until IS NULL OR held_until >= now());

-- a lapsed hold is not confirmed
UPDATE seats SET held_until = now() - interval '1 minute';
UPDATE seats SET held_until = NULL
WHERE seat = 'A7' AND owner = 'asha-1'
  AND (held_until IS NULL OR held_until >= now());
