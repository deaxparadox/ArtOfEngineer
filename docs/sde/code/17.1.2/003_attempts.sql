CREATE TABLE work_attempts (
    order_id uuid PRIMARY KEY REFERENCES orders(id),
    attempts integer NOT NULL CHECK (attempts BETWEEN 1 AND 3),
    needs_review boolean NOT NULL DEFAULT false
);
