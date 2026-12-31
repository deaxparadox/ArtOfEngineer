from copy import deepcopy

from lift import DOWN, UP, Lift


def cost(lift, floor, direction):
    """Floors travelled to take the call, if nothing new arrives."""
    trial = deepcopy(lift)
    trial.call(floor, direction)
    moves = 0
    while floor in trial.waiting[direction]:
        if trial.step() == "move":
            moves += 1
    return moves


def dispatch(lifts, floor, direction):
    best = min(lifts, key=lambda lift: cost(lift, floor, direction))
    best.call(floor, direction)
    return best


if __name__ == "__main__":
    rising, idle = Lift(0), Lift(0)
    rising.press(5)
    rising.step()                       # now at floor 1, going up
    for floor, direction in [(3, UP), (3, DOWN)]:
        costs = cost(rising, floor, direction), cost(idle, floor, direction)
        chosen = dispatch([rising, idle], floor, direction)
        print(floor, direction, costs,
              "rising" if chosen is rising else "idle")
