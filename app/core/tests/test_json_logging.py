import json
import logging
import sys
from http import HTTPStatus

from app.core.json_logging import JSONFormatter


def _record(
    msg: str = "hello %s",
    args: tuple[object, ...] = ("world",),
    exc_info: logging._SysExcInfoType | None = None,
) -> logging.LogRecord:
    return logging.LogRecord(
        name="app.test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=args,
        exc_info=exc_info,
    )


def test_formats_record_as_one_json_line() -> None:
    line = JSONFormatter().format(_record())

    assert "\n" not in line
    payload = json.loads(line)
    assert payload["level"] == "WARNING"
    assert payload["logger"] == "app.test"
    assert payload["message"] == "hello world"
    assert payload["timestamp"].endswith("+00:00")


def test_adds_extra_fields_at_top_level() -> None:
    record = _record()
    record.route = "/auth/me"
    record.status = HTTPStatus.UNAUTHORIZED.value
    record._private = "hidden"

    payload = json.loads(JSONFormatter().format(record))

    assert payload["route"] == "/auth/me"
    assert payload["status"] == HTTPStatus.UNAUTHORIZED
    assert "_private" not in payload
    assert "pathname" not in payload


def test_serializes_exception_and_unknown_types() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = _record(exc_info=sys.exc_info())
    record.obj = object()

    payload = json.loads(JSONFormatter().format(record))

    assert "ValueError: boom" in payload["exception"]
    assert payload["obj"].startswith("<object object")
