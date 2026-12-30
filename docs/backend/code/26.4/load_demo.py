from config import ConfigError, load

CASES = {
    "nothing set": {},
    "local": {"LIVE": "false", "PAYMENT_KEY": "sk_test_demo"},
    "LIVE forgotten": {"PAYMENT_KEY": "sk_test_demo"},
    "test key in live": {"LIVE": "true",
                         "PAYMENT_KEY": "sk_test_demo"},
    "typos": {"LIVE": "True", "PAYMENT_KEY": "sk_test_demo",
              "PAYMENT_TIMEOUT": "3s"},
}

if __name__ == "__main__":
    for label, env in CASES.items():
        try:
            print(f"{label}: {load(env)}")
        except ConfigError as error:
            print(f"{label}: REFUSED")
            for problem in error.problems:
                print("   ", problem)
