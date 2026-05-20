"""Capability for listing typed machine metric history."""

from datetime import date
from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.shared.metrics import metric_history_envelope
from app.agent.capabilities.specs import AgentCapabilitySpec


MetricScope = Literal["cpu", "ram", "disk"]


class MachineMetricHistoryListArgs(PaginationArgs):
    """Arguments for machine_metric_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    metric_type: MetricScope = Field(description="Machine metric scope.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


async def machine_metric_history_list(
    context: AgentCapabilityContext,
    machine_id: int,
    metric_type: str,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List metric history for one machine and one metric type."""
    return await metric_history_envelope(
        context,
        machine_id=machine_id,
        metric_type=metric_type,
        start=start,
        end=end,
        offset=offset,
        page_size=page_size,
        tool_name="machine_metric_history_list",
        message="Machine metric history listed.",
    )


SPEC = AgentCapabilitySpec(
    "machine_metric_history_list",
    "List metric history for one machine and metric type.",
    MachineMetricHistoryListArgs,
    machine_metric_history_list,
    category="machines",
    subcategory="metrics",
)
