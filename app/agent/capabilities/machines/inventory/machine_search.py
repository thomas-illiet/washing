"""Capability for searching machines."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineSearchArgs(PaginationArgs):
    """Arguments for machine_search."""

    query: str | None = Field(default=None, description="Optional free-text search term.")
    hostname: str | None = Field(default=None, description="Optional machine hostname.")
    external_id: str | None = Field(default=None, description="Optional provider-specific external id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def machine_search(
    context: AgentCapabilityContext,
    query: str | None = None,
    hostname: str | None = None,
    external_id: str | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Search machines by text, hostname, external id, application, or dimension."""
    client = context.client()
    return await envelope(
        "Machines searched.",
        lambda: product_api.list_machines(
            client,
            q=query,
            hostname=hostname,
            external_id=external_id,
            application_name=application,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_search",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "machine_search",
    "Search machines by text, hostname, external id, or filters.",
    MachineSearchArgs,
    machine_search,
    category="machines",
    subcategory="inventory",
)
