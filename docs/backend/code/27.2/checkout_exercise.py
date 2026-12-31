from booking import HoldExpired, Show
from checkout import buy


class FakeGateway:
    def __init__(self):
        self.log = []

    def charge(self, reference, amount):
        self.log.append(f"charge {amount}")

    def refund(self, reference):
        self.log.append("refund")


if __name__ == "__main__":
    for finished in (200, 400):
        show, gateway = Show(["A1"]), FakeGateway()
        hold = show.hold("asha", ["A1"], now=0)
        try:
            print(buy(show, gateway, hold, 500, lambda: finished))
        except HoldExpired as error:
            print(error)
        print(gateway.log)
