"""Capability for loading one platform."""

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class PlatformGetArgs(CapabilityArgs):
    """Arguments for platform_get."""

    platform_id: int = Field(gt=0, description="Platform id returned by platform_list.")


async def platform_get(context: AgentCapabilityContext, platform_id: int) -> dict[str, object]:
    """Get one platform by id."""
    client = context.client()
    return await envelope(
        "Platform loaded.",
        lambda: product_api.get_platform(client, platform_id),
        tool_name="platform_get",
    )


SPEC = AgentCapabilitySpec(
    name="platform_get",
    description="Get one Washing Machine platform by id.",
    args_schema=PlatformGetArgs,
    handler=platform_get,
    category="platforms",
)
