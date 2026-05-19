"""MCP tool for combined machine metric and flavor timelines."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine, list_machine_flavor_history, list_machine_metric_history
from app.mcp.core.shared import MachineId, OptionalDate, OptionalMetricScope, PageSize, ReadOnlyToolAnnotations

from ._shared import chronological, date_iso, machine_identity, metric_timeline


def register(mcp: FastMCP) -> None:
    """Register the machine_metric_and_flavor_timeline_get tool."""

    @mcp.tool(
        name="machine_metric_and_flavor_timeline_get",
        title="Get Machine Metric And Flavor Timeline",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics", "flavor-history"},
    )
    async def machine_metric_and_flavor_timeline_get(
        ctx: Context,
        machine_id: MachineId,
        metric_type: OptionalMetricScope = None,
        start: OptionalDate = None,
        end: OptionalDate = None,
        page_size: PageSize = 50,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Get metric history alongside flavor changes for one machine."""

        async def load_timeline() -> dict[str, Any]:
            machine = await get_machine(ctx, machine_id)
            flavor_history = await list_machine_flavor_history(ctx, machine_id, limit=page_size)
            scopes = [metric_type] if metric_type else ["cpu", "ram", "disk"]
            metrics = {
                scope: metric_timeline(
                    await list_machine_metric_history(
                        ctx,
                        machine_id=machine_id,
                        metric_type=scope,
                        start=start,
                        end=end,
                        limit=page_size,
                    )
                )
                for scope in scopes
            }
            return {
                "machine": machine_identity(machine),
                "period": {"start": date_iso(start), "end": date_iso(end)},
                "flavor_events": chronological(flavor_history.get("items", []), key="changed_at"),
                "metrics": metrics,
            }

        return await envelope(
            "Machine metric and flavor timeline loaded.",
            load_timeline,
            tool_name="machine_metric_and_flavor_timeline_get",
        )


__all__ = ["register"]
