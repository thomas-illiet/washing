"""Safe public summaries for LangChain tool tracing."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
import json
from typing import Any

from app.agent.capabilities import agent_tool_specs


MAX_STRING_CHARS = 240
MAX_MAPPING_KEYS = 12
MAX_SEQUENCE_ITEMS = 5
MAX_DEPTH = 3
REDACTED = "[redacted]"
SECRET_KEY_FRAGMENTS = (
    "api_key",
    "apikey",
    "authorization",
    "credential",
    "password",
    "private",
    "secret",
    "token",
)
PREFERRED_ITEM_KEYS = (
    "id",
    "name",
    "hostname",
    "external_id",
    "application_id",
    "machine_id",
    "platform_id",
    "environment",
    "region",
    "status",
)


def tool_metadata(name: str | None) -> dict[str, str | None]:
    """Return stable public metadata for one registered tool."""
    if not name:
        return {"category": None, "category_path": None}
    return _tool_metadata_by_name().get(name, {"category": None, "category_path": None})


def normalize_tool_arguments(value: Any) -> dict[str, Any]:
    """Return bounded, secret-redacted arguments for public tool traces."""
    parsed = parse_json_maybe(value)
    if parsed is None:
        return {}
    normalized = sanitize_public_value(parsed)
    if isinstance(normalized, dict):
        return normalized
    return {"value": normalized}


def summarize_tool_result(value: Any) -> tuple[str, str | None, dict[str, Any], str | None]:
    """Summarize a tool result envelope without exposing raw payloads."""
    parsed = parse_json_maybe(value)
    if isinstance(parsed, Mapping):
        status = _tool_status(parsed.get("status"))
        message = _safe_string(parsed.get("message"))
        error = _safe_string(parsed.get("error"))
        summary: dict[str, Any] = {}

        pagination = parsed.get("pagination")
        if isinstance(pagination, Mapping):
            summary["pagination"] = sanitize_public_value(pagination)

        if "data" in parsed:
            data_summary = summarize_tool_data(parsed.get("data"))
            if data_summary:
                summary["data"] = data_summary

        if not summary:
            summary = summarize_tool_data(parsed)
        return status, message, summary, error

    return "unknown", None, {"content": sanitize_public_value(parsed)}, None


def summarize_tool_data(value: Any) -> dict[str, Any]:
    """Build a compact structural summary of arbitrary tool data."""
    if isinstance(value, Mapping):
        safe_keys = _safe_mapping_keys(value)
        summary: dict[str, Any] = {}
        if safe_keys:
            summary["keys"] = safe_keys[:MAX_MAPPING_KEYS]

        items = value.get("items")
        if isinstance(items, Sequence) and not isinstance(items, (str, bytes, bytearray)):
            summary["item_count"] = len(items)
            summary["sample_items"] = [_summarize_item(item) for item in items[:MAX_SEQUENCE_ITEMS]]

        sample = _sample_mapping(value)
        if sample:
            summary["sample"] = sample
        return summary

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return {
            "item_count": len(value),
            "sample_items": [_summarize_item(item) for item in value[:MAX_SEQUENCE_ITEMS]],
        }

    if value is None:
        return {}
    return {"value": sanitize_public_value(value)}


def sanitize_public_value(value: Any, *, depth: int = 0) -> Any:
    """Convert values to bounded JSON-compatible data for public debug views."""
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, str):
        return _truncate(value)
    if depth >= MAX_DEPTH:
        return _truncate(str(value))
    if isinstance(value, Mapping):
        sanitized: dict[str, Any] = {}
        for key, item in list(value.items())[:MAX_MAPPING_KEYS]:
            key_text = str(key)
            if _is_secret_key(key_text):
                sanitized[key_text] = REDACTED
            else:
                sanitized[key_text] = sanitize_public_value(item, depth=depth + 1)
        return sanitized
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [sanitize_public_value(item, depth=depth + 1) for item in value[:MAX_SEQUENCE_ITEMS]]
    return _truncate(str(value))


def parse_json_maybe(value: Any) -> Any:
    """Decode JSON strings while preserving non-JSON values."""
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return ""
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return stripped
    return value


@lru_cache
def _tool_metadata_by_name() -> dict[str, dict[str, str | None]]:
    return {
        spec.name: {
            "category": spec.category,
            "category_path": spec.category_path,
        }
        for spec in agent_tool_specs()
    }


def _tool_status(value: Any) -> str:
    if value in {"success", "failed"}:
        return str(value)
    return "unknown"


def _safe_string(value: Any) -> str | None:
    if value is None:
        return None
    return _truncate(str(value))


def _truncate(value: str) -> str:
    if len(value) <= MAX_STRING_CHARS:
        return value
    return f"{value[: MAX_STRING_CHARS - 3]}..."


def _is_secret_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(fragment in normalized for fragment in SECRET_KEY_FRAGMENTS)


def _safe_mapping_keys(value: Mapping[Any, Any]) -> list[str]:
    return [str(key) for key in value if not _is_secret_key(str(key))]


def _sample_mapping(value: Mapping[Any, Any]) -> dict[str, Any]:
    sample: dict[str, Any] = {}
    for key in PREFERRED_ITEM_KEYS:
        if key in value and not _is_secret_key(key):
            sample[key] = sanitize_public_value(value[key])
    if sample:
        return sample

    for key, item in value.items():
        key_text = str(key)
        if _is_secret_key(key_text) or key_text == "items":
            continue
        if isinstance(item, Mapping | Sequence) and not isinstance(item, str):
            continue
        sample[key_text] = sanitize_public_value(item)
        if len(sample) >= MAX_SEQUENCE_ITEMS:
            break
    return sample


def _summarize_item(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        sample = _sample_mapping(value)
        if sample:
            return sample
        safe_keys = _safe_mapping_keys(value)
        return {"keys": safe_keys[:MAX_MAPPING_KEYS]} if safe_keys else {}
    return {"value": sanitize_public_value(value)}
