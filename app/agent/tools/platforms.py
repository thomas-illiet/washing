"""Platform tools exposed to the LangChain agent."""

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import PlatformGetArgs, PlatformListArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def platform_list(context: AgentToolContext, offset: int = 0, page_size: int = 25) -> dict[str, object]:
    """List platforms with pagination."""
    client = context.client()
    return await envelope(
        "Platforms listed.",
        lambda: product_api.list_platforms(client, offset=offset, limit=page_size),
        tool_name="platform_list",
        paginated=True,
    )


async def platform_get(context: AgentToolContext, platform_id: int) -> dict[str, object]:
    """Get one platform by id."""
    client = context.client()
    return await envelope(
        "Platform loaded.",
        lambda: product_api.get_platform(client, platform_id),
        tool_name="platform_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return platform tool specs."""
    return [
        AgentToolSpec(
            name="platform_list",
            description="List Washing Machine platforms with pagination.",
            args_schema=PlatformListArgs,
            handler=platform_list,
        ),
        AgentToolSpec(
            name="platform_get",
            description="Get one Washing Machine platform by id.",
            args_schema=PlatformGetArgs,
            handler=platform_get,
        ),
    ]
