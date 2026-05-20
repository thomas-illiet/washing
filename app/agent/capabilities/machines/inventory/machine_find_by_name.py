"""Capability for finding machines by name."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineFindByNameArgs(PaginationArgs):
    """Arguments for machine_find_by_name."""

    query: str = Field(description="Machine hostname or visible name.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def machine_find_by_name(
    context: AgentCapabilityContext,
    query: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Find machines by hostname or visible name."""
    client = context.client()
    return await envelope(
        "Machines found by name.",
        lambda: product_api.list_machines(
            client,
            hostname=query,
            platform_id=platform_id,
            environment=environment,
            region=region,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_find_by_name",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_find_by_name",
    "Find machines by hostname or visible name.",
    MachineFindByNameArgs,
    machine_find_by_name,
    category="machines",
    subcategory="inventory",
)
