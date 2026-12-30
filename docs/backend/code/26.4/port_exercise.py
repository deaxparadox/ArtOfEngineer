def read_port(env):
    text = env.get("PORT", "8000")
    if not (text.isascii() and text.isdigit()
            and 1 <= int(text) <= 65535):
        raise ValueError(f"PORT must be 1 to 65535, not {text!r}")
    return int(text)


if __name__ == "__main__":
    for env in ({}, {"PORT": "80"}, {"PORT": ""},
                {"PORT": "-1"}, {"PORT": "70000"}):
        try:
            print(env, "->", read_port(env))
        except ValueError as error:
            print(env, "->", error)
