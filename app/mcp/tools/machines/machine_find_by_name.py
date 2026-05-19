"""MCP tool for finding a machine by name."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machines
from app.mcp.core.shared import Offset, OptionalDimension, OptionalPositiveInt, PageSize, ReadOnlyToolAnnotations, SearchQuery
from internal.contracts.http.resources import MachineRead


def register(mcp: FastMCP) -> None:
    """Register the machine_find_by_name tool."""

    @mcp.tool(
        name="machine_find_by_name",
        title="Find Machine By Name",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "search"},
    )
    async def machine_find_by_name(
        ctx: Context,
        name: SearchQuery,
        platform_id: OptionalPositiveInt = None,
        environment: OptionalDimension = None,
        region: OptionalDimension = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineRead]]:
        """Find machines by hostname first, then by free-text name fallback."""

        async def load_matches() -> dict[str, Any]:
            exact = await list_machines(
                ctx,
                hostname=name,
                platform_id=platform_id,
                environment=environment,
                region=region,
                offset=offset,
                limit=page_size,
            )
            if exact.get("total", 0):
                return exact
            return await list_machines(
                ctx,
                q=name,
                platform_id=platform_id,
                environment=environment,
                region=region,
                offset=offset,
                limit=page_size,
            )

        return await envelope(
            "Machines found by name.",
            load_matches,
            tool_name="machine_find_by_name",
            paginated=True,
            data_model=MCPPaginatedData[MachineRead],
        )


__all__ = ["register"]
