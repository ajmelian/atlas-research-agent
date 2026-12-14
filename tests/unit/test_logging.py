from __future__ import annotations

import json
import logging

from atlas.observability.logging import JsonFormatter, configure_logging, get_logger, log_event


def test_json_formatter_redacts_message_and_extra_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="atlas.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="failure with token hf_abcdefghijklmnop",
        args=(),
        exc_info=None,
    )
    record.atlas_fields = {"api_key": "secret", "detail": "Bearer abcdefghijk"}
    payload = json.loads(formatter.format(record))
    raw = json.dumps(payload)
    assert "hf_abcdefghijklmnop" not in raw
    assert "abcdefghijk" not in raw
    assert payload["api_key"] == "***REDACTED***"
    assert payload["level"] == "INFO"


def test_configure_logging_and_log_event_do_not_crash() -> None:
    configure_logging("INFO")
    configure_logging("WARNING")
    logger = get_logger("atlas.test")
    log_event(logger, logging.INFO, "hello", token="hf_abcdefghijklmnop")
    assert logger.name == "atlas.test"
