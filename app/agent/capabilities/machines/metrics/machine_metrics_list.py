"""Capability for listing machine metric samples."""

from datetime import date
from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


MetricScope = Literal["cpu", "ram", "disk"]


class MachineMetricsListArgs(PaginationArgs):
    """Arguments for machine_metrics_list."""

    metric_type: MetricScope = Field(description="Machine metric scope.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    machine_id: int | None = Field(default=None, gt=0, description="Optional machine id.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


async def machine_metrics_list(
    context: AgentCapabilityContext,
    metric_type: str,
    platform_id: int | None = None,
    machine_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List metric samples across machines for one metric type."""
    client = context.client()
    return await envelope(
        "Machine metrics listed.",
        lambda: product_api.list_machine_metrics(
            client,
            metric_type=metric_type,
            platform_id=platform_id,
            machine_id=machine_id,
            start=start,
            end=end,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_metrics_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_metrics_list",
    "List metric samples across machines.",
    MachineMetricsListArgs,
    machine_metrics_list,
    category="machines",
    subcategory="metrics",
)
