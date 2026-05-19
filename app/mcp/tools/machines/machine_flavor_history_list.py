"""MCP tool for listing machine flavor history."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machine_flavor_history
from app.mcp.core.shared import MachineId, Offset, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineFlavorHistoryRead


def register(mcp: FastMCP) -> None:
    """Register the machine_flavor_history_list tool."""

    @mcp.tool(
        name="machine_flavor_history_list",
        title="List Machine Flavor History",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "flavor-history"},
    )
    async def machine_flavor_history_list(
        ctx: Context,
        machine_id: MachineId,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineFlavorHistoryRead]]:
        """List flavor change history for one machine."""

        return await envelope(
            "Machine flavor history listed.",
            lambda: list_machine_flavor_history(ctx, machine_id, offset=offset, limit=page_size),
            tool_name="machine_flavor_history_list",
            paginated=True,
            data_model=MCPPaginatedData[MachineFlavorHistoryRead],
        )


__all__ = ["register"]
