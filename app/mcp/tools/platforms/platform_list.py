"""MCP tool for listing platforms."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_platforms
from app.mcp.core.shared import Offset, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import PlatformRead


def register(mcp: FastMCP) -> None:
    """Register the platform_list tool."""

    @mcp.tool(
        name="platform_list",
        title="List Platforms",
        annotations=ReadOnlyToolAnnotations,
        tags={"platforms"},
    )
    async def platform_list(
        ctx: Context,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[PlatformRead]]:
        """List platforms with pagination."""

        return await envelope(
            "Platforms listed.",
            lambda: list_platforms(ctx, offset=offset, limit=page_size),
            tool_name="platform_list",
            paginated=True,
            data_model=MCPPaginatedData[PlatformRead],
        )


__all__ = ["register"]
