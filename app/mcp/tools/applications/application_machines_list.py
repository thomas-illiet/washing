"""MCP tool for listing machines represented by an application."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_application_machines
from app.mcp.core.shared import ApplicationId, Offset, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineRead


def register(mcp: FastMCP) -> None:
    """Register the application_machines_list tool."""

    @mcp.tool(
        name="application_machines_list",
        title="List Application Machines",
        annotations=ReadOnlyToolAnnotations,
        tags={"applications", "machines"},
    )
    async def application_machines_list(
        ctx: Context,
        application_id: ApplicationId,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineRead]]:
        """List machines represented by one application projection row."""

        return await envelope(
            "Application machines listed.",
            lambda: list_application_machines(ctx, application_id, offset=offset, limit=page_size),
            tool_name="application_machines_list",
            paginated=True,
            data_model=MCPPaginatedData[MachineRead],
        )


__all__ = ["register"]
