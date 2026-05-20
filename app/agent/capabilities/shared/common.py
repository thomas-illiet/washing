"""Common support helpers for agent capabilities."""

from datetime import date
from typing import Any


def chronological(items: list[dict[str, Any]], *, key: str) -> list[dict[str, Any]]:
    """Sort items by a date-like key in ascending order."""
    return sorted(items, key=lambda item: item.get(key) or "")


def as_float(value: object) -> float | None:
    """Convert numeric values to float while preserving nulls."""
    if value is None:
        return None
    return float(value)


def mb_to_gb(value: float | None, unit: object = "mb") -> float | None:
    """Return a GiB-friendly value for MB resources."""
    if value is None or unit != "mb":
        return None
    return round(value / 1024, 2)


def date_iso(value: date | None) -> str | None:
    """Serialize optional dates for composite outputs."""
    return value.isoformat() if value is not None else None
