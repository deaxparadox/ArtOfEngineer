from vending import Refused, State, VendingMachine


class ServiceableMachine(VendingMachine):
    def restock(self, slot, count):
        self._require(State.TAKING_MONEY)
        if self.paid:
            raise Refused("a customer has credit in the machine")
        if slot not in self.prices or count <= 0:
            raise Refused("unknown slot or bad count")
        self.stock[slot] += count


if __name__ == "__main__":
    machine = ServiceableMachine({}, {"chips": 15}, {})
    machine.insert(5)
    try:
        machine.restock("chips", 10)
    except Refused as error:
        print(error)
    machine.refund()
    machine.restock("chips", 10)
    print(machine.stock["chips"])
