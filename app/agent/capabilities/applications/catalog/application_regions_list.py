"""Capability for listing application regions."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationRegionsListArgs(CapabilityArgs):
    """Arguments for application_regions_list."""

    environment: str | None = Field(default=None, description="Optional environment filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def application_regions_list(
    context: AgentCapabilityContext,
    environment: str | None = None,
    platform_id: int | None = None,
) -> dict[str, Any]:
    """List available application regions."""
    client = context.client()
    return await envelope(
        "Application regions listed.",
        lambda: product_api.list_application_regions(client, environment=environment, platform_id=platform_id),
        tool_name="application_regions_list",
    )


SPEC = AgentCapabilitySpec(
    "application_regions_list",
    "List available application regions.",
    ApplicationRegionsListArgs,
    application_regions_list,
    category="applications",
    subcategory="catalog",
)
