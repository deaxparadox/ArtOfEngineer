import json
import logging
import sys
from contextvars import ContextVar

request_id = ContextVar("request_id", default="-")

FIELDS = ("order_id", "seats", "amount")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {"level": record.levelname,
                 "event": record.getMessage(),
                 "request_id": request_id.get()}
        for name in FIELDS:
            if hasattr(record, name):
                entry[name] = getattr(record, name)
        if record.exc_info:
            entry["exception"] = self.formatException(
                record.exc_info)
        return json.dumps(entry)


def setup():
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(logging.INFO)
