"""Emit and query two synthetic Guide terminal events."""
from datetime import UTC, datetime
import io
import json
import logging


class QuestionFormatter(logging.Formatter):
    def format(self, record):
        fields = record.question
        return json.dumps({
            "event": "question.finished",
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "service": "guide_edge",
            "level": record.levelname,
            "trace_id": fields["trace_id"],
            "outcome": fields["outcome"],
            "reason": fields["reason"],
            "elapsed_ms": fields["elapsed_ms"],
        })


def log_finished(logger, trace_id, reason, elapsed_ms):
    outcome, level = {
        "final_event_delivered": ("complete", logging.INFO),
        "proxy_read_timeout": ("interrupted", logging.WARNING),
    }[reason]
    logger.log(level, "Question finished", extra={"question": {
        "trace_id": trace_id,
        "outcome": outcome,
        "reason": reason,
        "elapsed_ms": elapsed_ms,
    }})


def main():
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(QuestionFormatter())
    logger = logging.Logger("guide.question", level=logging.INFO)
    logger.addHandler(handler)

    interrupted_id = "a" * 32
    log_finished(logger, interrupted_id, "proxy_read_timeout", 5_000)
    log_finished(logger, "b" * 32, "final_event_delivered", 1_400)

    lines = output.getvalue().splitlines()
    rows = [json.loads(line) for line in lines]
    interrupted = [row for row in rows if row["outcome"] == "interrupted"]
    assert len(rows) == 2 and len(interrupted) == 1
    record = interrupted[0]
    assert record["trace_id"] == interrupted_id
    assert record["elapsed_ms"] == 5_000 and record["level"] == "WARNING"
    assert set(record) == {
        "event", "time", "service", "level", "trace_id", "outcome",
        "reason", "elapsed_ms",
    }
    assert rows[1]["reason"] == "final_event_delivered"
    print(output.getvalue(), end="")


if __name__ == "__main__":
    main()
