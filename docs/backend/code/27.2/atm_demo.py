from atm import ATM, Refused
from bank import FakeBank

bank = FakeBank(balance=1000)
atm = ATM(bank, {500: 1, 200: 3})

def attempt(action, *args):
    try:
        print(action.__name__, args, "->", action(*args))
    except Refused as error:
        print(action.__name__, args, "refused:", error)

attempt(atm.withdraw, 600)
atm.insert("card-1")
attempt(atm.enter_pin, "0000")
attempt(atm.enter_pin, "1234")
attempt(atm.withdraw, 300)
attempt(atm.withdraw, 600)
attempt(atm.withdraw, 500)
print(bank.balance, atm.notes)
