"""Capability for listing machine metric averages."""

from datetime import date
from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


MetricScope = Literal["cpu", "ram", "disk"]
MetricAverageSortBy = Literal[
    "hostname",
    "average_usage_percent",
    "minimum_usage_percent",
    "peak_usage_percent",
    "sample_count",
]
SortOrder = Literal["asc", "desc"]


class MachineMetricAveragesListArgs(PaginationArgs):
    """Arguments for machine_metric_averages_list."""

    metric_type: MetricScope = Field(default="cpu", description="Machine metric scope.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    window_days: int = Field(default=30, ge=1, le=3650, description="Rolling window in days.")
    as_of: date | None = Field(default=None, description="Optional inclusive end date for the rolling window.")
    threshold_percent: float = Field(default=5.0, ge=0, le=100, description="Utilization threshold percent.")
    below_threshold_only: bool = Field(default=False, description="Return only machines below or equal to threshold.")
    sort_by: MetricAverageSortBy = Field(default="hostname", description="Metric average sort field.")
    sort_order: SortOrder = Field(default="asc", description="Metric average sort order.")


async def machine_metric_averages_list(
    context: AgentCapabilityContext,
    metric_type: MetricScope = "cpu",
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
    below_threshold_only: bool = False,
    sort_by: MetricAverageSortBy = "hostname",
    sort_order: SortOrder = "asc",
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List rolling average utilization across filtered machines."""
    client = context.client()
    return await envelope(
        "Machine metric averages listed.",
        lambda: product_api.list_machine_metric_averages(
            client,
            metric_type=metric_type,
            platform_id=platform_id,
            application=application,
            environment=environment,
            region=region,
            window_days=window_days,
            as_of=as_of,
            threshold_percent=threshold_percent,
            below_threshold_only=below_threshold_only,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_metric_averages_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_metric_averages_list",
    "List rolling average utilization across filtered machines.",
    MachineMetricAveragesListArgs,
    machine_metric_averages_list,
    category="machines",
    subcategory="metrics",
)
