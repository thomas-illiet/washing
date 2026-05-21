"""Capability for loading one platform's resource prices."""

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class PlatformResourcePricesGetArgs(CapabilityArgs):
    """Arguments for platform_resource_prices_get."""

    platform_id: int = Field(gt=0, description="Platform id returned by platform_list.")


async def platform_resource_prices_get(context: AgentCapabilityContext, platform_id: int) -> dict[str, object]:
    """Get configured CPU, RAM, and disk prices for one platform."""
    client = context.client()
    return await envelope(
        "Platform resource prices loaded.",
        lambda: product_api.get_platform_resource_prices(client, platform_id),
        tool_name="platform_resource_prices_get",
    )


SPEC = AgentCapabilitySpec(
    name="platform_resource_prices_get",
    description="Get CPU core, RAM GB, and disk GB unit prices for one platform.",
    args_schema=PlatformResourcePricesGetArgs,
    handler=platform_resource_prices_get,
    category="platforms",
)
