from db import connect


def setup(conn):
    conn.execute("DROP TABLE IF EXISTS till")
    conn.execute("CREATE TABLE till"
                 " (id int PRIMARY KEY, total int, version int)")
    conn.execute("INSERT INTO till VALUES (1, 0, 1)")


def read(conn):
    return conn.execute(
        "SELECT total, version FROM till WHERE id = 1").fetchone()


def overwrite(conn, seen, amount):
    conn.execute("UPDATE till SET total = %s WHERE id = 1",
                 [seen[0] + amount])


def save_if_unchanged(conn, seen, amount):
    total, version = seen
    return conn.execute(
        "UPDATE till SET total = %s, version = version + 1"
        " WHERE id = 1 AND version = %s",
        [total + amount, version]).rowcount == 1


if __name__ == "__main__":
    with connect() as a, connect() as b:
        setup(a)
        seen_a, seen_b = read(a), read(b)
        overwrite(a, seen_a, 300)
        overwrite(b, seen_b, 500)
        print("overwrite, total:", read(a)[0])

        setup(a)
        seen_a, seen_b = read(a), read(b)
        print("first saves:", save_if_unchanged(a, seen_a, 300))
        print("second saves:", save_if_unchanged(b, seen_b, 500))
        print("second retries:", save_if_unchanged(b, read(b), 500))
        print("versioned, total:", read(a)[0])
