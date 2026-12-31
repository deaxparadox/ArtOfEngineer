free = {"small": 2, "medium": 2, "large": 1}


def enter(size):
    if free[size] == 0:
        return False
    free[size] -= 1
    return True


def leave(size):
    free[size] += 1


if __name__ == "__main__":
    enter("medium")
    leave("large")      # the driver, or the attendant, picks the wrong one
    print(free)
