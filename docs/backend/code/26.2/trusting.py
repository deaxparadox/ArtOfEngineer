PRICE = 500


def total(request):
    return request["price"] * len(request["seats"])


if __name__ == "__main__":
    print(total({"seats": ["A1", "A2"], "price": 1}))
    print(total({"seats": "A12", "price": PRICE}))
    print(total({"seats": ["A1"], "price": -PRICE}))
