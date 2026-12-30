class Order:
    """An order always has seats and a total that matches them."""

    def __init__(self, seats, price):
        if isinstance(seats, str):
            raise ValueError("seats must be a list of names")
        if not seats:
            raise ValueError("an order needs at least one seat")
        if len(set(seats)) != len(seats):
            raise ValueError("a seat is listed twice")
        if type(price) is not int or price <= 0:
            raise ValueError("price must be a positive whole number")
        self._seats = tuple(seats)
        self._price = price

    @property
    def total(self):
        return self._price * len(self._seats)

    def remove(self, seat):
        remaining = tuple(s for s in self._seats if s != seat)
        if not remaining:
            raise ValueError("cancel the order instead")
        self._seats = remaining


if __name__ == "__main__":
    order = Order(["A1"], 500)
    for attempt in (lambda: Order([], 500),
                    lambda: Order("A12", 500),
                    lambda: order.remove("A1")):
        try:
            attempt()
        except ValueError as error:
            print("refused:", error)
    print("order still costs", order.total)
