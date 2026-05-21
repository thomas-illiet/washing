"""Capability for machine capacity summaries."""

from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


CapacityGroupBy = Literal["application", "environment", "region", "platform"]
CapacitySortBy = Literal["hostname", "application", "environment", "region", "cpu", "ram_mb", "disk_mb"]
SortOrder = Literal["asc", "desc"]


class MachineCapacitySummaryGetArgs(PaginationArgs):
    """Arguments for machine_capacity_summary_get."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    min_cpu: float | None = Field(default=None, ge=0, description="Optional minimum CPU cores.")
    max_cpu: float | None = Field(default=None, ge=0, description="Optional maximum CPU cores.")
    min_ram_mb: float | None = Field(default=None, ge=0, description="Optional minimum RAM MB.")
    max_ram_mb: float | None = Field(default=None, ge=0, description="Optional maximum RAM MB.")
    min_disk_mb: float | None = Field(default=None, ge=0, description="Optional minimum disk MB.")
    max_disk_mb: float | None = Field(default=None, ge=0, description="Optional maximum disk MB.")
    group_by: CapacityGroupBy | None = Field(default=None, description="Optional grouping dimension.")
    include_costs: bool = Field(default=False, description="Include capacity cost estimates from platform prices.")
    sort_by: CapacitySortBy = Field(default="hostname", description="Machine row sort field.")
    sort_order: SortOrder = Field(default="asc", description="Machine row sort order.")


async def machine_capacity_summary_get(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    min_cpu: float | None = None,
    max_cpu: float | None = None,
    min_ram_mb: float | None = None,
    max_ram_mb: float | None = None,
    min_disk_mb: float | None = None,
    max_disk_mb: float | None = None,
    group_by: CapacityGroupBy | None = None,
    include_costs: bool = False,
    sort_by: CapacitySortBy = "hostname",
    sort_order: SortOrder = "asc",
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Get current capacity totals and matching machine rows."""
    client = context.client()
    return await envelope(
        "Machine capacity summary loaded.",
        lambda: product_api.get_machine_capacity_summary(
            client,
            platform_id=platform_id,
            application=application,
            environment=environment,
            region=region,
            min_cpu=min_cpu,
            max_cpu=max_cpu,
            min_ram_mb=min_ram_mb,
            max_ram_mb=max_ram_mb,
            min_disk_mb=min_disk_mb,
            max_disk_mb=max_disk_mb,
            group_by=group_by,
            include_costs=include_costs,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_capacity_summary_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_capacity_summary_get",
    "Get machine capacity totals, optional costs, groups, and filtered machine rows.",
    MachineCapacitySummaryGetArgs,
    machine_capacity_summary_get,
    category="machines",
    subcategory="capacity",
)
