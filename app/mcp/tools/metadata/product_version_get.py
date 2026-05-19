"""MCP tool for reading product version metadata."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_product_version
from app.mcp.core.shared import ReadOnlyToolAnnotations
from internal.contracts.http.resources import ProductVersionRead


def register(mcp: FastMCP) -> None:
    """Register the product_version_get tool."""

    @mcp.tool(
        name="product_version_get",
        title="Get Product Version",
        annotations=ReadOnlyToolAnnotations,
        tags={"metadata"},
    )
    async def product_version_get(ctx: Context) -> MCPEnvelope[ProductVersionRead]:
        """Get product version metadata."""

        return await envelope(
            "Product version loaded.",
            lambda: get_product_version(ctx),
            tool_name="product_version_get",
            data_model=ProductVersionRead,
        )


__all__ = ["register"]
