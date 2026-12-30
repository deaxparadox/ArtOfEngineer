import os


def pay(amount):
    key = os.environ.get("PAYMENT_KEY", "sk_test_demo")
    live = os.environ.get("LIVE", "false")
    mode = "LIVE" if live else "test"
    return f"charged {amount} with {key[:7]} in {mode} mode"


if __name__ == "__main__":
    print(pay(500))
