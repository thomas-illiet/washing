"""MCP tool for reading one platform."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_platform
from app.mcp.core.shared import PlatformId, ReadOnlyToolAnnotations
from internal.contracts.http.resources import PlatformRead


def register(mcp: FastMCP) -> None:
    """Register the platform_get tool."""

    @mcp.tool(
        name="platform_get",
        title="Get Platform",
        annotations=ReadOnlyToolAnnotations,
        tags={"platforms"},
    )
    async def platform_get(ctx: Context, platform_id: PlatformId) -> MCPEnvelope[PlatformRead]:
        """Get one platform by id."""

        return await envelope(
            "Platform loaded.",
            lambda: get_platform(ctx, platform_id),
            tool_name="platform_get",
            data_model=PlatformRead,
        )


__all__ = ["register"]
