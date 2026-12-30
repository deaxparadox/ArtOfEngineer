import os

import psycopg

DSN = os.environ["SEAT_DB"]          # no default: fail at start-up


def connect():
    return psycopg.connect(DSN, autocommit=True)


def reset(*seats):
    with connect() as conn:
        conn.execute("DROP TABLE IF EXISTS seats")
        conn.execute(
            "CREATE TABLE seats (seat text PRIMARY KEY, owner text)")
        for seat in seats:
            conn.execute(
                "INSERT INTO seats (seat) VALUES (%s)", [seat])


def owners():
    with connect() as conn:
        return dict(conn.execute(
            "SELECT seat, owner FROM seats ORDER BY seat"))
