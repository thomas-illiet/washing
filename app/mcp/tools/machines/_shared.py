"""Shared helpers for machine MCP tools."""

from datetime import date
from typing import Any

from fastmcp import Context

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machine_metric_history
from app.mcp.core.shared import MetricScope
from internal.contracts.http.resources import MachineMetricRead


async def metric_history_envelope(
    ctx: Context,
    *,
    machine_id: int,
    metric_type: str,
    start: date | None,
    end: date | None,
    offset: int,
    page_size: int,
    tool_name: str,
    message: str,
) -> MCPEnvelope[MCPPaginatedData[MachineMetricRead]]:
    """Return a typed metric history envelope for one metric scope."""

    return await envelope(
        message,
        lambda: list_machine_metric_history(
            ctx,
            machine_id=machine_id,
            metric_type=metric_type,
            start=start,
            end=end,
            offset=offset,
            limit=page_size,
        ),
        tool_name=tool_name,
        paginated=True,
        data_model=MCPPaginatedData[MachineMetricRead],
    )


async def metric_summary_envelope(
    ctx: Context,
    *,
    machine_id: int,
    metric_type: MetricScope,
    start: date | None,
    end: date | None,
    sample_limit: int,
    tool_name: str,
    message: str,
) -> MCPEnvelope[dict[str, Any]]:
    """Return one metric summary envelope."""

    async def load_summary() -> dict[str, Any]:
        payload = await list_machine_metric_history(
            ctx,
            machine_id=machine_id,
            metric_type=metric_type,
            start=start,
            end=end,
            limit=sample_limit,
        )
        return metric_summary(payload, metric_type)

    return await envelope(message, load_summary, tool_name=tool_name)


def machine_identity(machine: dict[str, Any]) -> dict[str, Any]:
    """Return stable machine identity fields for composite outputs."""

    return {
        "id": machine.get("id"),
        "hostname": machine.get("hostname"),
        "external_id": machine.get("external_id"),
        "application": machine.get("application"),
        "environment": machine.get("environment"),
        "region": machine.get("region"),
        "platform_id": machine.get("platform_id"),
    }


def capacity_from_machine(machine: dict[str, Any]) -> dict[str, Any]:
    """Return current machine capacity with explicit units."""

    return {
        "cpu": {"value": machine.get("cpu"), "unit": "cores"},
        "ram": {"value": machine.get("ram_mb"), "unit": "mb", "gb": mb_to_gb(as_float(machine.get("ram_mb")))},
        "disk": {"value": machine.get("disk_mb"), "unit": "mb", "gb": mb_to_gb(as_float(machine.get("disk_mb")))},
    }


def machine_reclaimable_resources(optimization: dict[str, Any] | None) -> dict[str, Any]:
    """Calculate CPU and RAM reclaimable capacity from a machine optimization."""

    if not optimization:
        return {
            "cpu": empty_reclaimable("cores"),
            "ram": empty_reclaimable("mb"),
        }
    resources = optimization.get("resources", {})
    return {
        "cpu": resource_reclaimable(resources.get("cpu", {})),
        "ram": resource_reclaimable(resources.get("ram", {})),
    }


def resource_reclaimable(resource: dict[str, Any]) -> dict[str, Any]:
    """Calculate reclaimable and additional capacity for one resource."""

    unit = resource.get("unit")
    current = as_float(resource.get("current"))
    recommended = as_float(resource.get("recommended"))
    delta = recommended - current if current is not None and recommended is not None else None
    reclaimable = max(0.0, -delta) if delta is not None else 0.0
    additional = max(0.0, delta) if delta is not None else 0.0
    return {
        "status": resource.get("status"),
        "action": resource.get("action"),
        "unit": unit,
        "current": current,
        "recommended": recommended,
        "delta": delta,
        "reclaimable_capacity": reclaimable,
        "additional_capacity": additional,
        "reclaimable_gb": mb_to_gb(reclaimable, unit),
        "additional_gb": mb_to_gb(additional, unit),
        "utilization_percent": resource.get("utilization_percent"),
        "reason": resource.get("reason"),
    }


def empty_reclaimable(unit: str) -> dict[str, Any]:
    """Return an empty reclaimable payload when no optimization exists."""

    return {
        "status": None,
        "action": None,
        "unit": unit,
        "current": None,
        "recommended": None,
        "delta": None,
        "reclaimable_capacity": 0.0,
        "additional_capacity": 0.0,
        "reclaimable_gb": None,
        "additional_gb": None,
        "utilization_percent": None,
        "reason": "optimization_unavailable",
    }


def metric_summary(payload: dict[str, Any], metric_type: str) -> dict[str, Any]:
    """Summarize one page of metric samples."""

    items = payload.get("items", [])
    values = [as_float(item.get("value")) for item in items]
    numeric_values = [value for value in values if value is not None]
    dates = [item.get("date") for item in items if item.get("date")]
    latest_item = max(items, key=lambda item: item.get("date", "")) if items else None
    earliest_item = min(items, key=lambda item: item.get("date", "")) if items else None
    return {
        "metric_type": metric_type,
        "unit": "percent",
        "sample_count": len(numeric_values),
        "total_available": payload.get("total", len(items)),
        "truncated": payload.get("total", len(items)) > len(items),
        "average": round(sum(numeric_values) / len(numeric_values), 2) if numeric_values else None,
        "peak": max(numeric_values) if numeric_values else None,
        "minimum": min(numeric_values) if numeric_values else None,
        "first_date": min(dates) if dates else None,
        "last_date": max(dates) if dates else None,
        "first_sample": earliest_item,
        "last_sample": latest_item,
    }


def metric_timeline(payload: dict[str, Any]) -> dict[str, Any]:
    """Return chronological metric samples with pagination metadata."""

    return {
        "total": payload.get("total", 0),
        "items": chronological(payload.get("items", []), key="date"),
    }


def chronological(items: list[dict[str, Any]], *, key: str) -> list[dict[str, Any]]:
    """Sort items by a date-like key in ascending order."""

    return sorted(items, key=lambda item: item.get(key) or "")


def resolution_label(candidate_count: int) -> str:
    """Return a compact resolution label for identity search results."""

    if candidate_count == 0:
        return "not_found"
    if candidate_count == 1:
        return "unique"
    return "ambiguous"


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


__all__ = [
    "capacity_from_machine",
    "chronological",
    "date_iso",
    "machine_identity",
    "machine_reclaimable_resources",
    "metric_history_envelope",
    "metric_summary",
    "metric_summary_envelope",
    "metric_timeline",
    "resolution_label",
]
