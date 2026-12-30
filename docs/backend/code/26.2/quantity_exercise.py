from request import InvalidRequest


def parse_quantity(value):
    if type(value) is not int or not 1 <= value <= 6:
        raise InvalidRequest(["quantity: a whole number, 1 to 6"])
    return value


if __name__ == "__main__":
    for value in (2, "2", 2.0, True, 0, 7, None):
        try:
            parse_quantity(value)
            print(repr(value), "accepted")
        except InvalidRequest:
            print(repr(value), "refused")
