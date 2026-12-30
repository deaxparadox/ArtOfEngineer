import os
import sys

from config import ConfigError, load


def main(env):
    try:
        config = load(env)
    except ConfigError as error:
        for problem in error.problems:
            print("config:", problem, file=sys.stderr)
        return 1
    print("starting with", config)
    return 0


if __name__ == "__main__":
    sys.exit(main(os.environ))
