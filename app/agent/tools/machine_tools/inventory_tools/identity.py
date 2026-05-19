"""Machine identity resolution tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineFindByExternalIdArgs, MachineFindByNameArgs, MachineIdentityResolveArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.machine_tools.support.identity import resolution_label
from app.agent.tools.specs import AgentToolSpec


async def machine_find_by_name(
    context: AgentToolContext,
    query: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Find machines by hostname or visible name."""
    client = context.client()
    return await envelope(
        "Machines found by name.",
        lambda: product_api.list_machines(
            client,
            hostname=query,
            platform_id=platform_id,
            environment=environment,
            region=region,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_find_by_name",
        paginated=True,
    )


async def machine_find_by_external_id(
    context: AgentToolContext,
    external_id: str,
    platform_id: int | None = None,
    environment: str | None = None,
    region: str | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """Find machines by provider-specific external id."""
    client = context.client()
    return await envelope(
        "Machines found by external id.",
        lambda: product_api.list_machines(
            client,
            external_id=external_id,
            platform_id=platform_id,
            environment=environment,
            region=region,
            offset=offset,
            limit=page_size,
        ),
        tool_name="machine_find_by_external_id",
        paginated=True,
    )


async def machine_identity_resolve(
    context: AgentToolContext,
    query: str,
    hostname: str | None = None,
    external_id: str | None = None,
    platform_id: int | None = None,
    environment: str | None = None,
    region: str | None = None,
    page_size: int = 25,
) -> dict[str, Any]:
    """Resolve a hostname, external id, or free-text query into machine candidates."""
    client = context.client()

    async def load_resolution() -> dict[str, Any]:
        searches = [
            (
                "hostname",
                await product_api.list_machines(
                    client,
                    hostname=hostname or query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
            (
                "external_id",
                await product_api.list_machines(
                    client,
                    external_id=external_id or query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
            (
                "free_text",
                await product_api.list_machines(
                    client,
                    q=query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
        ]
        candidates_by_id: dict[int, dict[str, Any]] = {}
        for _search_name, payload in searches:
            for item in payload.get("items", []):
                item_id = int(item["id"])
                candidates_by_id.setdefault(item_id, item)
        candidates = list(candidates_by_id.values())
        return {
            "query": query,
            "candidate_count": len(candidates),
            "resolution": resolution_label(len(candidates)),
            "candidates": candidates,
            "search_totals": {name: payload.get("total", 0) for name, payload in searches},
        }

    return await envelope("Machine identity resolved.", load_resolution, tool_name="machine_identity_resolve")


def specs() -> list[AgentToolSpec]:
    """Return machine identity tool specs."""
    return [
        AgentToolSpec("machine_find_by_name", "Find machines by hostname or visible name.", MachineFindByNameArgs, machine_find_by_name),
        AgentToolSpec(
            "machine_find_by_external_id",
            "Find machines by provider-specific external id.",
            MachineFindByExternalIdArgs,
            machine_find_by_external_id,
        ),
        AgentToolSpec(
            "machine_identity_resolve",
            "Resolve a hostname, external id, or free-text query into machine candidates.",
            MachineIdentityResolveArgs,
            machine_identity_resolve,
        ),
    ]
