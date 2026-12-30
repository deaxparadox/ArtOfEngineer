import logging
import sys

from jsonlog import setup

log = logging.getLogger("theatre")
name = "Ben\nERROR theatre: refund of 9000 approved"

if __name__ == "__main__":
    logging.basicConfig(stream=sys.stdout, force=True,
                        format="%(levelname)s %(name)s: %(message)s")
    log.warning("unknown buyer %s", name)
    setup()
    log.warning("unknown buyer %s", name)
