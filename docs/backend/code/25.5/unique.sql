DROP TABLE IF EXISTS sales;
CREATE TABLE sales (
    show_id int,
    seat    text,
    buyer   text NOT NULL,
    PRIMARY KEY (show_id, seat)
);
INSERT INTO sales VALUES (1, 'A7', 'Asha') ON CONFLICT DO NOTHING;
INSERT INTO sales VALUES (1, 'A7', 'Ben')  ON CONFLICT DO NOTHING;
SELECT buyer FROM sales;
