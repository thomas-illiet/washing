"""MCP tool for resolving machine identity candidates."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import list_machines
from app.mcp.core.shared import (
    OptionalDimension,
    OptionalExternalId,
    OptionalHostname,
    OptionalPositiveInt,
    PageSize,
    ReadOnlyToolAnnotations,
    SearchQuery,
)

from ._shared import resolution_label


def register(mcp: FastMCP) -> None:
    """Register the machine_identity_resolve tool."""

    @mcp.tool(
        name="machine_identity_resolve",
        title="Resolve Machine Identity",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "search"},
    )
    async def machine_identity_resolve(
        ctx: Context,
        query: SearchQuery,
        hostname: OptionalHostname = None,
        external_id: OptionalExternalId = None,
        platform_id: OptionalPositiveInt = None,
        environment: OptionalDimension = None,
        region: OptionalDimension = None,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Resolve a hostname, external id, or free-text query into machine candidates."""

        async def load_resolution() -> dict[str, Any]:
            candidates_by_id: dict[int, dict[str, Any]] = {}
            searches = [
                (
                    "hostname",
                    await list_machines(
                        ctx,
                        hostname=hostname or query,
                        platform_id=platform_id,
                        environment=environment,
                        region=region,
                        limit=page_size,
                    ),
                ),
                (
                    "external_id",
                    await list_machines(
                        ctx,
                        external_id=external_id or query,
                        platform_id=platform_id,
                        environment=environment,
                        region=region,
                        limit=page_size,
                    ),
                ),
                (
                    "free_text",
                    await list_machines(
                        ctx,
                        q=query,
                        platform_id=platform_id,
                        environment=environment,
                        region=region,
                        limit=page_size,
                    ),
                ),
            ]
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

        return await envelope(
            "Machine identity resolved.",
            load_resolution,
            tool_name="machine_identity_resolve",
        )


__all__ = ["register"]
