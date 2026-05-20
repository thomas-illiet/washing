"""Capability for summarizing disk metric history."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.metrics import metric_summary_envelope
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineDiskMetricSummaryGetArgs(CapabilityArgs):
    """Arguments for machine_disk_metric_summary_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")
    sample_limit: int = Field(default=200, ge=1, le=200, description="Maximum number of samples to summarize.")


async def machine_disk_metric_summary_get(
    context: AgentCapabilityContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Summarize disk metric history for one machine."""
    return await metric_summary_envelope(
        context,
        machine_id=machine_id,
        metric_type="disk",
        start=start,
        end=end,
        sample_limit=sample_limit,
        tool_name="machine_disk_metric_summary_get",
        message="Machine disk metric summary loaded.",
    )


SPEC = AgentCapabilitySpec(
    "machine_disk_metric_summary_get",
    "Summarize disk metric history for one machine.",
    MachineDiskMetricSummaryGetArgs,
    machine_disk_metric_summary_get,
    category="machines",
    subcategory="metrics",
)
