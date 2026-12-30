from snapshot_seat_map import SeatMap

TOTAL = 10


def summary(seats, between):
    sold = len(seats.snapshot())
    between()                        # another buyer gets in here
    free = TOTAL - len(seats.snapshot())
    return sold, free


def summary_once(seats, between):
    view = seats.snapshot()          # take it once
    sold = len(view)
    between()
    free = TOTAL - len(view)
    return sold, free


for read in (summary, summary_once):
    seats = SeatMap()
    sold, free = read(seats, lambda: seats.book("A1", "Asha"))
    print(f"{read.__name__}: sold {sold} + free {free} = {sold + free}")
