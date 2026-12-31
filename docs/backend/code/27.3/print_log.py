def log(message):
    print(message)
    with open("/no/such/dir/theatre.log", "a") as f:
        f.write(message + "\n")


def sell(seat):
    log(f"selling {seat}")
    return "sold"


if __name__ == "__main__":
    try:
        print(sell("A1"))
    except OSError as error:
        print("sale failed:", type(error).__name__)
