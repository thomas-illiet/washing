"""Capability for listing application environments."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationEnvironmentsListArgs(CapabilityArgs):
    """Arguments for application_environments_list."""

    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


async def application_environments_list(
    context: AgentCapabilityContext,
    region: str | None = None,
    platform_id: int | None = None,
) -> dict[str, Any]:
    """List available application environments."""
    client = context.client()
    return await envelope(
        "Application environments listed.",
        lambda: product_api.list_application_environments(client, region=region, platform_id=platform_id),
        tool_name="application_environments_list",
    )


SPEC = AgentCapabilitySpec(
    "application_environments_list",
    "List available application environments.",
    ApplicationEnvironmentsListArgs,
    application_environments_list,
    category="applications",
    subcategory="catalog",
)
