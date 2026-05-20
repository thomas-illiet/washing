"""Utility tools exposed to the LangChain agent."""

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import EmptyArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def resource_prices_get(context: AgentToolContext) -> dict[str, object]:
    """Get configured CPU, RAM, and disk resource prices."""
    client = context.client()
    return await envelope(
        "Resource prices loaded.",
        lambda: product_api.get_resource_prices(client),
        tool_name="resource_prices_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return utility tool specs."""
    return [
        AgentToolSpec(
            name="resource_prices_get",
            description="Get configured CPU core, RAM GB, and disk GB unit prices.",
            args_schema=EmptyArgs,
            handler=resource_prices_get,
        )
    ]
