"""Machine inventory listing and search tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineListArgs, MachineSearchArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def machine_list(
    context: AgentToolContext,
    application_id: int | None = None,
    application_name: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines with application and dimension filters."""
    client = context.client()
    return await envelope(
        "Machines listed.",
        lambda: product_api.list_machines(
            client,
            application_id=application_id,
            application_name=application_name,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_list",
        paginated=True,
    )


async def machine_search(
    context: AgentToolContext,
    query: str | None = None,
    hostname: str | None = None,
    external_id: str | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Search machines by text, hostname, external id, application, or dimension."""
    client = context.client()
    return await envelope(
        "Machines searched.",
        lambda: product_api.list_machines(
            client,
            q=query,
            hostname=hostname,
            external_id=external_id,
            application_name=application,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_search",
        paginated=True,
    )


def specs() -> list[AgentToolSpec]:
    """Return machine inventory listing tool specs."""
    return [
        AgentToolSpec("machine_list", "List machines with application and dimension filters.", MachineListArgs, machine_list),
        AgentToolSpec("machine_search", "Search machines by text, hostname, external id, or filters.", MachineSearchArgs, machine_search),
    ]
