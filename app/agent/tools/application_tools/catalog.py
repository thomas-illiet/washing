"""Application catalog and discovery tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import (
    ApplicationEnvironmentsArgs,
    ApplicationGetArgs,
    ApplicationListArgs,
    ApplicationMachinesByNameListArgs,
    ApplicationMachinesListArgs,
    ApplicationRegionsArgs,
    ApplicationSearchArgs,
)
from app.agent.tools.application_tools.helpers import with_machine_display_names
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def application_list(
    context: AgentToolContext,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List applications with explicit filters and pagination."""
    client = context.client()
    return await envelope(
        "Applications listed.",
        lambda: product_api.list_applications(
            client,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="application_list",
        paginated=True,
    )


async def application_search(
    context: AgentToolContext,
    query: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Search applications by text plus optional filters."""
    client = context.client()
    return await envelope(
        "Applications searched.",
        lambda: product_api.list_applications(
            client,
            q=query,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        ),
        tool_name="application_search",
        paginated=True,
    )


async def application_get(context: AgentToolContext, application_id: int) -> dict[str, Any]:
    """Get a short application detail by id."""
    client = context.client()
    return await envelope(
        "Application loaded.",
        lambda: product_api.get_application(client, application_id),
        tool_name="application_get",
    )


async def application_regions_list(
    context: AgentToolContext,
    environment: str | None = None,
    platform_id: int | None = None,
) -> dict[str, Any]:
    """List available application regions."""
    client = context.client()
    return await envelope(
        "Application regions listed.",
        lambda: product_api.list_application_regions(client, environment=environment, platform_id=platform_id),
        tool_name="application_regions_list",
    )


async def application_environments_list(
    context: AgentToolContext,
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


async def application_machines_list(
    context: AgentToolContext,
    application_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines represented by one application projection row."""
    client = context.client()

    async def load_machines() -> dict[str, Any]:
        payload = await product_api.list_application_machines(client, application_id, offset=offset, limit=page_size)
        return with_machine_display_names(payload)

    return await envelope(
        "Application machines listed.",
        load_machines,
        tool_name="application_machines_list",
        paginated=True,
    )


async def application_machines_by_name_list(
    context: AgentToolContext,
    name: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines for one application name across optional dimensions."""
    client = context.client()

    async def load_machines() -> dict[str, Any]:
        payload = await product_api.list_application_machines_by_name(
            client,
            name=name,
            environment=environment,
            region=region,
            platform_id=platform_id,
            offset=offset,
            limit=page_size,
        )
        return with_machine_display_names(payload)

    return await envelope(
        "Application machines listed.",
        load_machines,
        tool_name="application_machines_by_name_list",
        paginated=True,
    )


def specs() -> list[AgentToolSpec]:
    """Return application catalog tool specs."""
    return [
        AgentToolSpec("application_list", "List applications with filters and pagination.", ApplicationListArgs, application_list),
        AgentToolSpec("application_search", "Search applications by text and optional filters.", ApplicationSearchArgs, application_search),
        AgentToolSpec("application_get", "Get one application by id.", ApplicationGetArgs, application_get),
        AgentToolSpec("application_regions_list", "List available application regions.", ApplicationRegionsArgs, application_regions_list),
        AgentToolSpec(
            "application_environments_list",
            "List available application environments.",
            ApplicationEnvironmentsArgs,
            application_environments_list,
        ),
        AgentToolSpec(
            "application_machines_by_name_list",
            "List machine names and hostnames for one application name. Omit environment to include all environments.",
            ApplicationMachinesByNameListArgs,
            application_machines_by_name_list,
        ),
        AgentToolSpec(
            "application_machines_list",
            "List machine names and hostnames for one application.",
            ApplicationMachinesListArgs,
            application_machines_list,
        ),
    ]
