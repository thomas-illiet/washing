"""MCP tool for finding a machine by external id."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machines
from app.mcp.core.shared import Offset, OptionalDimension, OptionalPositiveInt, PageSize, ReadOnlyToolAnnotations, SearchQuery
from internal.contracts.http.resources import MachineRead


def register(mcp: FastMCP) -> None:
    """Register the machine_find_by_external_id tool."""

    @mcp.tool(
        name="machine_find_by_external_id",
        title="Find Machine By External Id",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "search"},
    )
    async def machine_find_by_external_id(
        ctx: Context,
        external_id: SearchQuery,
        platform_id: OptionalPositiveInt = None,
        environment: OptionalDimension = None,
        region: OptionalDimension = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineRead]]:
        """Find machines by provider-specific external id."""

        return await envelope(
            "Machines found by external id.",
            lambda: list_machines(
                ctx,
                external_id=external_id,
                platform_id=platform_id,
                environment=environment,
                region=region,
                offset=offset,
                limit=page_size,
            ),
            tool_name="machine_find_by_external_id",
            paginated=True,
            data_model=MCPPaginatedData[MachineRead],
        )


__all__ = ["register"]
