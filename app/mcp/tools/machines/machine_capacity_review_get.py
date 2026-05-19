"""MCP tool for machine capacity reviews."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import (
    get_machine,
    get_machine_current_optimization,
    get_machine_latest_metrics,
    list_machine_flavor_history,
    list_machine_metric_history,
)
from app.mcp.core.shared import MachineId, OptionalDate, PageSize, ReadOnlyToolAnnotations

from ._shared import capacity_from_machine, machine_reclaimable_resources, metric_summary


def register(mcp: FastMCP) -> None:
    """Register the machine_capacity_review_get tool."""

    @mcp.tool(
        name="machine_capacity_review_get",
        title="Get Machine Capacity Review",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics", "capacity", "optimizations"},
    )
    async def machine_capacity_review_get(
        ctx: Context,
        machine_id: MachineId,
        start: OptionalDate = None,
        end: OptionalDate = None,
        sample_limit: PageSize = 200,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Get machine identity, capacity, metrics, flavor history, and optimization."""

        async def load_review() -> dict[str, Any]:
            machine = await get_machine(ctx, machine_id)
            latest_metrics = await get_machine_latest_metrics(ctx, machine_id)
            optimization = await get_machine_current_optimization(ctx, machine_id)
            flavor_history = await list_machine_flavor_history(ctx, machine_id, limit=25)
            summaries = {
                scope: metric_summary(
                    await list_machine_metric_history(
                        ctx,
                        machine_id=machine_id,
                        metric_type=scope,
                        start=start,
                        end=end,
                        limit=sample_limit,
                    ),
                    scope,
                )
                for scope in ("cpu", "ram", "disk")
            }
            return {
                "machine": machine,
                "current_capacity": capacity_from_machine(machine),
                "latest_metrics": latest_metrics,
                "metric_summaries": summaries,
                "flavor_history": {
                    "total": flavor_history.get("total", 0),
                    "items": flavor_history.get("items", []),
                },
                "current_optimization": optimization,
                "reclaimable_capacity": machine_reclaimable_resources(optimization),
            }

        return await envelope(
            "Machine capacity review loaded.",
            load_review,
            tool_name="machine_capacity_review_get",
        )


__all__ = ["register"]
