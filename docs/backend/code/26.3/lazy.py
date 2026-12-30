import logging


class Report:
    built = 0

    def __str__(self):
        Report.built += 1
        return "a long report"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    log = logging.getLogger("theatre")
    log.debug(f"report: {Report()}")
    print("f-string built it:", Report.built)
    log.debug("report: %s", Report())
    print("after %s form:", Report.built)
