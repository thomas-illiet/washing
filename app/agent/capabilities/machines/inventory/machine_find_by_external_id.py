"""Capability for finding machines by external id."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineFindByExternalIdArgs(PaginationArgs):
    """Arguments for machine_find_by_external_id."""

    external_id: str = Field(description="Provider-specific machine external id.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def machine_find_by_external_id(
    context: AgentCapabilityContext,
    external_id: str,
    platform_id: int | None = None,
    environment: str | None = None,
    region: str | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Find machines by provider-specific external id."""
    client = context.client()
    return await envelope(
        "Machines found by external id.",
        lambda: product_api.list_machines(
            client,
            external_id=external_id,
            platform_id=platform_id,
            environment=environment,
            region=region,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_find_by_external_id",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_find_by_external_id",
    "Find machines by provider-specific external id.",
    MachineFindByExternalIdArgs,
    machine_find_by_external_id,
    category="machines",
    subcategory="inventory",
)
