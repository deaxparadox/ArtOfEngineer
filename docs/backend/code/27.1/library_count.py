on_shelf = {"Hamlet": 2}


def borrow(title):
    if on_shelf[title] == 0:
        return False
    on_shelf[title] -= 1
    return True


def give_back(title):
    on_shelf[title] += 1


if __name__ == "__main__":
    borrow("Hamlet")
    give_back("Hamlet")
    give_back("Hamlet")        # scanned twice at the desk
    print(on_shelf)
