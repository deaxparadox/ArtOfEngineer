from actor import Actor


class SeatActor(Actor):
    def __init__(self, journal):
        super().__init__()
        self.journal = journal            # survives a restart
        self.seats = {}
        self.start()

    def start(self):
        """Fresh state, rebuilt from what was recorded."""
        self.seats = dict(self.journal)

    def handle(self, message):
        buyer, seat = message
        if not seat[1:].isdigit():
            raise ValueError(f"bad seat name {seat!r}")
        if seat in self.seats:
            return "taken"
        self.journal.append((seat, buyer))
        self.seats[seat] = buyer
        return "yours"
