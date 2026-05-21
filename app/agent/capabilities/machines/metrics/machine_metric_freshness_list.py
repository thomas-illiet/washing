"""Capability for listing machine metric freshness."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineMetricFreshnessListArgs(PaginationArgs):
    """Arguments for machine_metric_freshness_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    stale_after_days: int = Field(default=7, ge=1, le=3650, description="Days before a metric is considered stale.")
    as_of: date | None = Field(default=None, description="Optional freshness reference date.")
    stale_or_missing_only: bool = Field(default=False, description="Return only stale or missing metric rows.")


async def machine_metric_freshness_list(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    stale_after_days: int = 7,
    as_of: date | None = None,
    stale_or_missing_only: bool = False,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List latest metric dates with stale/missing status."""
    client = context.client()
    return await envelope(
        "Machine metric freshness listed.",
        lambda: product_api.list_machine_metric_freshness(
            client,
            platform_id=platform_id,
            application=application,
            environment=environment,
            region=region,
            stale_after_days=stale_after_days,
            as_of=as_of,
            stale_or_missing_only=stale_or_missing_only,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_metric_freshness_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_metric_freshness_list",
    "List latest metric dates with stale/missing status for filtered machines.",
    MachineMetricFreshnessListArgs,
    machine_metric_freshness_list,
    category="machines",
    subcategory="metrics",
)
