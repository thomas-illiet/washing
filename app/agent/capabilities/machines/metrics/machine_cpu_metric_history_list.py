"""Capability for listing CPU metric history."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.shared.metrics import metric_history_envelope
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineCpuMetricHistoryListArgs(PaginationArgs):
    """Arguments for machine_cpu_metric_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


async def machine_cpu_metric_history_list(
    context: AgentCapabilityContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List CPU metric history for one machine."""
    return await metric_history_envelope(
        context,
        machine_id=machine_id,
        metric_type="cpu",
        start=start,
        end=end,
        offset=offset,
        page_size=page_size,
        tool_name="machine_cpu_metric_history_list",
        message="Machine CPU metric history listed.",
    )


SPEC = AgentCapabilitySpec(
    "machine_cpu_metric_history_list",
    "List CPU metric history for one machine.",
    MachineCpuMetricHistoryListArgs,
    machine_cpu_metric_history_list,
    category="machines",
    subcategory="metrics",
)
