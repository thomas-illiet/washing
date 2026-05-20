"""Capability for configured resource prices."""

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ResourcePricesGetArgs(CapabilityArgs):
    """Arguments for resource_prices_get."""


async def resource_prices_get(context: AgentCapabilityContext) -> dict[str, object]:
    """Get configured CPU, RAM, and disk resource prices."""
    client = context.client()
    return await envelope(
        "Resource prices loaded.",
        lambda: product_api.get_resource_prices(client),
        tool_name="resource_prices_get",
    )


SPEC = AgentCapabilitySpec(
    name="resource_prices_get",
    description="Get configured CPU core, RAM GB, and disk GB unit prices.",
    args_schema=ResourcePricesGetArgs,
    handler=resource_prices_get,
    category="utilities",
)
