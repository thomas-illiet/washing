"""Capability for listing flavor changes across machines."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineFlavorChangesListArgs(PaginationArgs):
    """Arguments for machine_flavor_changes_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    machine_id: int | None = Field(default=None, gt=0, description="Optional machine id.")
    source_provisioner_id: int | None = Field(default=None, gt=0, description="Optional source provisioner id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


async def machine_flavor_changes_list(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    machine_id: int | None = None,
    source_provisioner_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List flavor changes across filtered machines."""
    client = context.client()
    return await envelope(
        "Machine flavor changes listed.",
        lambda: product_api.list_flavor_history(
            client,
            platform_id=platform_id,
            machine_id=machine_id,
            source_provisioner_id=source_provisioner_id,
            application=application,
            environment=environment,
            region=region,
            start=start,
            end=end,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_flavor_changes_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_flavor_changes_list",
    "List flavor changes across machines with inventory and date filters.",
    MachineFlavorChangesListArgs,
    machine_flavor_changes_list,
    category="machines",
    subcategory="flavors",
)
