import itertools
import unittest

from lift import DOWN, UP, Lift

FLOORS = range(4)


def subsets(floors):
    floors = list(floors)
    for size in range(len(floors) + 1):
        yield from itertools.combinations(floors, size)


class LiftTests(unittest.TestCase):
    def test_every_small_request_set_is_served(self):
        longest = 0
        for start, inside, up, down in itertools.product(
                FLOORS, subsets(FLOORS), subsets(range(3)),
                subsets(range(1, 4))):
            lift = Lift(start)
            for floor in inside:
                lift.press(floor)
            for floor in up:
                lift.call(floor, UP)
            for floor in down:
                lift.call(floor, DOWN)
            ticks = 0
            while lift.step() != "idle":
                ticks += 1
                self.assertIn(lift.floor, FLOORS)
                self.assertLess(ticks, 40)
            longest = max(longest, ticks)
        self.assertEqual(longest, 11)

    def test_down_caller_is_passed_on_the_way_up(self):
        lift = Lift(0)
        lift.press(3)
        lift.call(1, DOWN)
        stops = []
        while (action := lift.step()) != "idle":
            if action == "stop":
                stops.append(lift.floor)
        self.assertEqual(stops, [3, 1])


if __name__ == "__main__":
    unittest.main()
