"""Capability for listing platforms."""

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class PlatformListArgs(PaginationArgs):
    """Arguments for platform_list."""


async def platform_list(context: AgentCapabilityContext, offset: int = 0, page_size: int = 25) -> dict[str, object]:
    """List platforms with pagination."""
    client = context.client()
    return await envelope(
        "Platforms listed.",
        lambda: product_api.list_platforms(client, offset=offset, limit=page_size),
        tool_name="platform_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    name="platform_list",
    description="List Washing Machine platforms with pagination.",
    args_schema=PlatformListArgs,
    handler=platform_list,
    category="platforms",
)
