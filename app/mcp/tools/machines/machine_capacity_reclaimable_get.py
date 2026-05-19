"""MCP tool for calculating reclaimable machine capacity."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine, get_machine_current_optimization
from app.mcp.core.shared import MachineId, ReadOnlyToolAnnotations

from ._shared import capacity_from_machine, machine_identity, machine_reclaimable_resources


def register(mcp: FastMCP) -> None:
    """Register the machine_capacity_reclaimable_get tool."""

    @mcp.tool(
        name="machine_capacity_reclaimable_get",
        title="Get Machine Reclaimable Capacity",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "capacity", "optimizations"},
    )
    async def machine_capacity_reclaimable_get(ctx: Context, machine_id: MachineId) -> MCPEnvelope[dict[str, Any]]:
        """Calculate CPU and RAM reclaimable capacity for one machine."""

        async def load_reclaimable() -> dict[str, Any]:
            machine = await get_machine(ctx, machine_id)
            optimization = await get_machine_current_optimization(ctx, machine_id)
            return {
                "machine": machine_identity(machine),
                "current_capacity": capacity_from_machine(machine),
                "optimization_status": optimization.get("status") if optimization else None,
                "optimization_action": optimization.get("action") if optimization else None,
                "computed_at": optimization.get("computed_at") if optimization else None,
                "resources": machine_reclaimable_resources(optimization),
            }

        return await envelope(
            "Machine reclaimable capacity calculated.",
            load_reclaimable,
            tool_name="machine_capacity_reclaimable_get",
        )


__all__ = ["register"]
