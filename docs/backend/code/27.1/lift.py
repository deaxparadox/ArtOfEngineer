UP, DOWN, IDLE = 1, -1, 0


class Lift:
    def __init__(self, floor=0):
        self.floor = floor
        self.direction = IDLE
        self.inside = set()                      # floors pressed in the car
        self.waiting = {UP: set(), DOWN: set()}  # hall calls

    def call(self, floor, direction):
        self.waiting[direction].add(floor)

    def press(self, floor):
        self.inside.add(floor)

    def _stops(self):
        return self.inside | self.waiting[UP] | self.waiting[DOWN]

    def _ahead(self):
        return any((f - self.floor) * self.direction > 0
                   for f in self._stops())

    def _start(self):
        target = min(self._stops(),
                     key=lambda f: (abs(f - self.floor), f))
        if target > self.floor:
            self.direction = UP
        elif target < self.floor:
            self.direction = DOWN
        else:
            self.direction = DOWN if target in self.waiting[DOWN] else UP

    def step(self):
        """One tick: open the doors here, or move one floor."""
        if not self._stops():
            self.direction = IDLE
            return "idle"
        if self.direction == IDLE:
            self._start()
        if (not self._ahead()
                and self.floor not in self.waiting[self.direction]):
            self.direction = -self.direction
        if (self.floor in self.inside
                or self.floor in self.waiting[self.direction]):
            self.inside.discard(self.floor)
            self.waiting[self.direction].discard(self.floor)
            return "stop"
        self.floor += self.direction
        return "move"
