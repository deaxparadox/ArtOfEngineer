from pause import MeetHere, together


class SeatMap:
    def __init__(self, pause=lambda: None):
        self.holders = {}            # seat -> name
        self.pause = pause           # test hook, does nothing in use

    def book(self, seat, name):
        if seat in self.holders:     # check
            return False
        self.pause()
        self.holders[seat] = name    # act
        return True


if __name__ == "__main__":
    seats = SeatMap(pause=MeetHere())
    answers = together(lambda: seats.book("A7", "Asha"),
                       lambda: seats.book("A7", "Ben"))
    print("answers:", answers)
    print("owners of A7:", len([s for s in seats.holders if s == "A7"]))
