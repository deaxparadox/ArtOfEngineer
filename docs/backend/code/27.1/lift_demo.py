from lift import DOWN, Lift

ARROW = {1: "up", -1: "down", 0: "-"}

lift = Lift(floor=0)
lift.press(5)
lift.call(3, DOWN)
while (action := lift.step()) != "idle":
    if action == "stop":
        print(f"stop at {lift.floor}, going {ARROW[lift.direction]}")
