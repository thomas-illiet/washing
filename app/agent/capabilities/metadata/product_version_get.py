"""Capability for product version metadata."""

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProductVersionGetArgs(CapabilityArgs):
    """Arguments for product_version_get."""


async def product_version_get(context: AgentCapabilityContext) -> dict[str, object]:
    """Get product version metadata."""
    client = context.client()
    return await envelope(
        "Product version loaded.",
        lambda: product_api.get_product_version(client),
        tool_name="product_version_get",
    )


SPEC = AgentCapabilitySpec(
    name="product_version_get",
    description="Get Washing Machine product version metadata.",
    args_schema=ProductVersionGetArgs,
    handler=product_version_get,
    category="metadata",
)
