import logging
import sys

log = logging.getLogger("theatre.payments")

if __name__ == "__main__":
    logging.basicConfig(stream=sys.stdout, level=logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    log.debug("raw provider reply: %s", {"status": "ok"})
    log.info("charged %d for order %s", 500, "o-1")
    log.warning("provider slow, retry %d of %d", 1, 3)
    log.error("charge failed for order %s", "o-2")
    try:
        {}["amout"]
    except KeyError:
        log.exception("unexpected error for order %s", "o-3")
