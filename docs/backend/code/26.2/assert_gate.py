def refund(amount):
    assert amount > 0, "refund must be positive"
    return f"refunded {amount}"


if __name__ == "__main__":
    try:
        print(refund(-500))
    except AssertionError as error:
        print("AssertionError:", error)
