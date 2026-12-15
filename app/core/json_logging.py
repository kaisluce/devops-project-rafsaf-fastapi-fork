# Structured JSON logs written to stdout, one object per line.
#
# Every record gets "timestamp", "level", "logger" and "message".
# Values passed with `logger.info("...", extra={"key": value})` are added
# as top-level fields, so Loki can filter on them with `| json`.

import datetime
import json
import logging
from typing import Any

# Attributes every LogRecord has, plus uvicorn's ANSI-coloured copy of the
# message; anything else was passed with `extra=`.
_STANDARD_ATTRS = frozenset(
    logging.LogRecord("", 0, "", 0, "", None, None).__dict__.keys()
) | {"message", "asctime", "taskName", "color_message"}


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.datetime.fromtimestamp(
                record.created, tz=datetime.UTC
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for key, value in record.__dict__.items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str, ensure_ascii=False)
