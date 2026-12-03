"""Structured, machine-readable logging (JSON lines).

Every inference call, batch run and training step emits one JSON object per line
with ``timestamp``, ``level``, ``event`` and contextual fields. The same records
are written to stdout (Docker/Kubernetes) and optionally to ``logs/inference.jsonl``
where the log-metrics and drift scripts can consume them.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)

_STANDARD_ATTRS = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module",
    "exc_info", "exc_text", "stack_info", "lineno", "funcName", "created", "msecs",
    "relativeCreated", "thread", "threadName", "processName", "process", "taskName",
    "message", "asctime",
}


class JsonFormatter(logging.Formatter):
    """Format a log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = REQUEST_ID.get()
        if request_id:
            payload["request_id"] = request_id
        for key, value in record.__dict__.items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                try:
                    json.dumps(value)
                    payload[key] = value
                except TypeError:
                    payload[key] = repr(value)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(
    level: str | int = "INFO",
    log_file: str | Path | None = None,
    *,
    json_stdout: bool = True,
    force: bool = False,
) -> logging.Logger:
    """Configure the root logger once and return it.

    ``FI_LOG_FILE`` is honoured when ``log_file`` is not given, which lets the
    Docker image write to a mounted volume without code changes.
    """
    root = logging.getLogger()
    if getattr(root, "_fi_configured", False) and not force:
        return root

    for handler in list(root.handlers):
        root.removeHandler(handler)

    numeric_level = getattr(logging, str(level).upper(), logging.INFO) if isinstance(level, str) else level
    root.setLevel(numeric_level)
    formatter = JsonFormatter()

    if json_stdout:
        stream = logging.StreamHandler(sys.stdout)
        stream.setFormatter(formatter)
        root.addHandler(stream)

    target = log_file if log_file is not None else os.getenv("FI_LOG_FILE")
    if target:
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    root._fi_configured = True  # type: ignore[attr-defined]
    return root


def get_logger(name: str = "football_intelligence") -> logging.Logger:
    return logging.getLogger(name)


def log_event(logger: logging.Logger, event: str, level: int = logging.INFO, **fields: Any) -> None:
    """Emit one structured event. ``event`` is always present for log parsing."""
    logger.log(level, event, extra={"event": event, **fields})


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Read a JSON-lines file, skipping malformed lines (useful for live logs)."""
    records: list[dict[str, Any]] = []
    p = Path(path)
    if not p.exists():
        return records
    with p.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records
