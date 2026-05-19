"""MCP tool for listing machine optimizations represented by an application."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_application_optimizations
from app.mcp.core.shared import ApplicationId, Offset, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineOptimizationRead


def register(mcp: FastMCP) -> None:
    """Register the application_optimizations_list tool."""

    @mcp.tool(
        name="application_optimizations_list",
        title="List Application Machine Optimizations",
        annotations=ReadOnlyToolAnnotations,
        tags={"applications", "optimizations"},
    )
    async def application_optimizations_list(
        ctx: Context,
        application_id: ApplicationId,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineOptimizationRead]]:
        """List current machine optimizations represented by one application."""

        return await envelope(
            "Application machine optimizations listed.",
            lambda: list_application_optimizations(ctx, application_id, offset=offset, limit=page_size),
            tool_name="application_optimizations_list",
            paginated=True,
            data_model=MCPPaginatedData[MachineOptimizationRead],
        )


__all__ = ["register"]
