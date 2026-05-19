"""MCP tool for reading machine current capacity."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine
from app.mcp.core.shared import MachineId, ReadOnlyToolAnnotations

from ._shared import capacity_from_machine, machine_identity


def register(mcp: FastMCP) -> None:
    """Register the machine_current_capacity_get tool."""

    @mcp.tool(
        name="machine_current_capacity_get",
        title="Get Machine Current Capacity",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "capacity"},
    )
    async def machine_current_capacity_get(ctx: Context, machine_id: MachineId) -> MCPEnvelope[dict[str, Any]]:
        """Get the current CPU, RAM, and disk capacity for one machine."""

        async def load_capacity() -> dict[str, Any]:
            machine = await get_machine(ctx, machine_id)
            return {
                "machine": machine_identity(machine),
                "capacity": capacity_from_machine(machine),
            }

        return await envelope(
            "Machine current capacity loaded.",
            load_capacity,
            tool_name="machine_current_capacity_get",
        )


__all__ = ["register"]
