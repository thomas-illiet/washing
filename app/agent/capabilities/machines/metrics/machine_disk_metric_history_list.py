"""Capability for listing disk metric history."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.shared.metrics import metric_history_envelope
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineDiskMetricHistoryListArgs(PaginationArgs):
    """Arguments for machine_disk_metric_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


async def machine_disk_metric_history_list(
    context: AgentCapabilityContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List disk metric history for one machine."""
    return await metric_history_envelope(
        context,
        machine_id=machine_id,
        metric_type="disk",
        start=start,
        end=end,
        offset=offset,
        page_size=page_size,
        tool_name="machine_disk_metric_history_list",
        message="Machine disk metric history listed.",
    )


SPEC = AgentCapabilitySpec(
    "machine_disk_metric_history_list",
    "List disk metric history for one machine.",
    MachineDiskMetricHistoryListArgs,
    machine_disk_metric_history_list,
    category="machines",
    subcategory="metrics",
)
