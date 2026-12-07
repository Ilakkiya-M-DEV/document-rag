import json
import logging
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Format log records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, str] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        event = getattr(record, "event", None)
        if event:
            payload["event"] = str(event)
        method = getattr(record, "method", None)
        if method:
            payload["method"] = str(method)
        path = getattr(record, "path", None)
        if path:
            payload["path"] = str(path)
        error_type = getattr(record, "error_type", None)
        if error_type:
            payload["error_type"] = str(error_type)
        for field in ("document_id", "file_type", "file_size"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = str(value)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(log_level: str) -> None:
    """Set up concise structured logging for the application."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(
        level=log_level,
        handlers=[handler],
        force=True,
    )
