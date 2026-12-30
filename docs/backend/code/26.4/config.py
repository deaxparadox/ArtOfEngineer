from dataclasses import dataclass, field


class ConfigError(Exception):
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Config:
    live: bool
    payment_key: str = field(repr=False)     # keep out of logs
    timeout: float = 3.0


def load(env):
    """Read and check every setting once. env is a mapping."""
    problems = []

    mode = env.get("LIVE", "")
    if mode not in ("true", "false"):
        problems.append(f"LIVE must be true or false, not {mode!r}")
    live = mode == "true"

    key = env.get("PAYMENT_KEY", "")
    wanted = "sk_live_" if live else "sk_test_"
    if not key:
        problems.append("PAYMENT_KEY is not set")
    elif mode in ("true", "false") and not key.startswith(wanted):
        problems.append(f"PAYMENT_KEY must start with {wanted}")

    text = env.get("PAYMENT_TIMEOUT", "3.0")
    try:
        timeout = float(text)
    except ValueError:
        timeout = 0.0
    if not 0 < timeout <= 30:
        problems.append(
            f"PAYMENT_TIMEOUT must be over 0, at most 30, not {text!r}")

    if problems:
        raise ConfigError(problems)
    return Config(live, key, timeout)
