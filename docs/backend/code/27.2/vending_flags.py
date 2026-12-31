class Machine:
    def __init__(self):
        self.paid = 0
        self.dispensing = False

    def insert(self, coin):
        self.paid += coin

    def refund(self):
        paid, self.paid = self.paid, 0
        return paid

    def choose(self, price):
        if self.paid >= price:
            self.dispensing = True      # the motor starts turning

    def dropped(self):
        self.paid = 0
        self.dispensing = False


if __name__ == "__main__":
    machine = Machine()
    machine.insert(20)
    machine.choose(20)
    print("returned", machine.refund())   # pressed while the motor turns
    machine.dropped()
    print("and the snack dropped too")
