"""MCP tool for machine flavor timelines."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine, list_machine_flavor_history
from app.mcp.core.shared import MachineId, PageSize, ReadOnlyToolAnnotations

from ._shared import capacity_from_machine, chronological, machine_identity


def register(mcp: FastMCP) -> None:
    """Register the machine_flavor_timeline_get tool."""

    @mcp.tool(
        name="machine_flavor_timeline_get",
        title="Get Machine Flavor Timeline",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "flavor-history"},
    )
    async def machine_flavor_timeline_get(
        ctx: Context,
        machine_id: MachineId,
        page_size: PageSize = 200,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Get chronological flavor history for one machine."""

        async def load_timeline() -> dict[str, Any]:
            machine = await get_machine(ctx, machine_id)
            history = await list_machine_flavor_history(ctx, machine_id, limit=page_size)
            return {
                "machine": machine_identity(machine),
                "current_capacity": capacity_from_machine(machine),
                "history_total": history.get("total", 0),
                "events": chronological(history.get("items", []), key="changed_at"),
            }

        return await envelope(
            "Machine flavor timeline loaded.",
            load_timeline,
            tool_name="machine_flavor_timeline_get",
        )


__all__ = ["register"]
