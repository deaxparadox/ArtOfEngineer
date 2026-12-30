from db import connect


class SeatStore:
    """Seat ownership in PostgreSQL, shared by every process."""

    def book(self, request_id, seats):
        """Book every seat in seats, or none of them.

        Repeating a request that succeeded succeeds again.
        """
        wanted = sorted(set(seats))
        with connect() as conn, conn.transaction():
            rows = conn.execute(
                "SELECT seat, owner FROM seats"
                " WHERE seat = ANY(%s)"
                " ORDER BY seat FOR UPDATE",
                [wanted]).fetchall()
            if len(rows) != len(wanted):
                return False                 # no such seat
            if any(o not in (None, request_id) for _, o in rows):
                return False
            conn.execute(
                "UPDATE seats SET owner = %s WHERE seat = ANY(%s)",
                [request_id, wanted])
            return True
