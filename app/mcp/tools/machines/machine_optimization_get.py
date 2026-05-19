"""MCP tool for reading one machine optimization."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine_optimization
from app.mcp.core.shared import MachineId, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineOptimizationRead


def register(mcp: FastMCP) -> None:
    """Register the machine_optimization_get tool."""

    @mcp.tool(
        name="machine_optimization_get",
        title="Get Machine Optimization",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "optimizations"},
    )
    async def machine_optimization_get(
        ctx: Context,
        machine_id: MachineId,
    ) -> MCPEnvelope[MachineOptimizationRead]:
        """Get current optimization for one machine."""

        return await envelope(
            "Machine optimization loaded.",
            lambda: get_machine_optimization(ctx, machine_id),
            tool_name="machine_optimization_get",
            data_model=MachineOptimizationRead,
        )


__all__ = ["register"]
