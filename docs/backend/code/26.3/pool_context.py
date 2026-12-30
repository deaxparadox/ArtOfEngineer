import logging
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

from jsonlog import request_id, setup

log = logging.getLogger("theatre")


def send_email():
    log.info("email sent")


if __name__ == "__main__":
    setup()
    request_id.set("req-a")
    with ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(send_email).result()
        pool.submit(copy_context().run, send_email).result()
