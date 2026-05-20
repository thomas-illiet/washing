"""Machine metric support helpers."""

from datetime import date
from typing import Any

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.common import as_float, chronological


async def metric_history_envelope(
    context: AgentCapabilityContext,
    *,
    machine_id: int,
    metric_type: str,
    start: date | None,
    end: date | None,
    offset: int,
    page_size: int,
    tool_name: str,
    message: str,
) -> dict[str, Any]:
    """Return a metric history envelope for one metric scope."""
    client = context.client()
    return await envelope(
        message,
        lambda: product_api.list_machine_metric_history(
            client,
            machine_id=machine_id,
            metric_type=metric_type,
            start=start,
            end=end,
            offset=offset,
            limit=page_size,
        ),
        tool_name=tool_name,
        paginated=True,
    )


async def metric_summary_envelope(
    context: AgentCapabilityContext,
    *,
    machine_id: int,
    metric_type: str,
    start: date | None,
    end: date | None,
    sample_limit: int,
    tool_name: str,
    message: str,
) -> dict[str, Any]:
    """Return one metric summary envelope."""
    client = context.client()

    async def load_summary() -> dict[str, Any]:
        payload = await product_api.list_machine_metric_history(
            client,
            machine_id=machine_id,
            metric_type=metric_type,
            start=start,
            end=end,
            limit=sample_limit,
        )
        return metric_summary(payload, metric_type)

    return await envelope(message, load_summary, tool_name=tool_name)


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
