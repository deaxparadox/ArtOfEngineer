from vending import Refused, VendingMachine

machine = VendingMachine({"chips": 2}, {"chips": 15}, {5: 1})

def attempt(action, *args):
    try:
        print(action.__name__, args, "->", action(*args))
    except Refused as error:
        print(action.__name__, args, "refused:", error)

attempt(machine.insert, 10)
attempt(machine.choose, "chips")
attempt(machine.insert, 10)
attempt(machine.choose, "chips")
attempt(machine.refund)
attempt(machine.dropped)
attempt(machine.insert, 20)
attempt(machine.choose, "chips")
attempt(machine.refund)
