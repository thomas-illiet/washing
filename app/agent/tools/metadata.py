"""Metadata tools exposed to the LangChain agent."""

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import EmptyArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def product_version_get(context: AgentToolContext) -> dict[str, object]:
    """Get product version metadata."""
    client = context.client()
    return await envelope(
        "Product version loaded.",
        lambda: product_api.get_product_version(client),
        tool_name="product_version_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return metadata tool specs."""
    return [
        AgentToolSpec(
            name="product_version_get",
            description="Get Washing Machine product version metadata.",
            args_schema=EmptyArgs,
            handler=product_version_get,
        )
    ]
