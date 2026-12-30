import logging
import threading

from jsonlog import request_id, setup

log = logging.getLogger("theatre")


def charge(order_id):
    # no request_id parameter, yet the line carries it
    log.info("charge sent", extra={"order_id": order_id,
                                   "amount": 500})


def handle(rid, order_id, meet):
    token = request_id.set(rid)
    try:
        log.info("booking started", extra={"order_id": order_id,
                                           "seats": ["A7"]})
        meet.wait()                  # both requests are now open
        charge(order_id)
        if order_id == "o-2":
            log.error("charge refused",
                      extra={"order_id": order_id})
    finally:
        request_id.reset(token)      # the thread may be reused


if __name__ == "__main__":
    setup()
    meet = threading.Barrier(2)
    first = threading.Thread(target=handle,
                             args=("req-a", "o-1", meet))
    second = threading.Thread(target=handle,
                              args=("req-b", "o-2", meet))
    first.start()
    second.start()
    first.join()
    second.join()
