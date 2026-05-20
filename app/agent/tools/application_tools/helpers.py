"""Shared helpers for application agent tools."""

from typing import Any


def paginated_preview(payload: dict[str, Any]) -> dict[str, Any]:
    """Keep the API pagination shape in composite outputs."""
    return {
        "items": payload.get("items", []),
        "offset": payload.get("offset", 0),
        "limit": payload.get("limit", 0),
        "total": payload.get("total", 0),
    }


def with_machine_display_names(payload: dict[str, Any]) -> dict[str, Any]:
    """Add a name-first label for machine lists consumed by the agent."""
    return {
        **payload,
        "items": [
            machine_with_display_name(item) if isinstance(item, dict) else item
            for item in payload.get("items", [])
        ],
    }


def machine_with_display_name(machine: dict[str, Any]) -> dict[str, Any]:
    """Expose hostname as name so final answers naturally use server names."""
    display_name = machine.get("name") or machine.get("hostname")
    if display_name is None:
        return machine
    return {"name": display_name, **machine}


def application_resource_reclaimable(resource: dict[str, Any]) -> dict[str, Any]:
    """Calculate reclaimable and additional capacity for an application resource summary."""
    current = as_float(resource.get("current_total"))
    recommended = as_float(resource.get("recommended_total"))
    delta = recommended - current if current is not None and recommended is not None else None
    reclaimable = max(0.0, -delta) if delta is not None else 0.0
    additional = max(0.0, delta) if delta is not None else 0.0
    return {
        "unit": resource.get("unit"),
        "current": current,
        "recommended": recommended,
        "delta": delta,
        "reclaimable_capacity": reclaimable,
        "additional_capacity": additional,
        "reclaimable_gb": mb_to_gb(reclaimable, resource.get("unit")),
        "additional_gb": mb_to_gb(additional, resource.get("unit")),
        "average_utilization_percent": resource.get("average_utilization_percent"),
        "reasons": resource.get("reasons", []),
    }


def as_float(value: object) -> float | None:
    """Convert numeric values to float while preserving nulls."""
    if value is None:
        return None
    return float(value)


def mb_to_gb(value: float, unit: object) -> float | None:
    """Return a GiB-friendly value for MB resources."""
    if unit != "mb":
        return None
    return round(value / 1024, 2)
