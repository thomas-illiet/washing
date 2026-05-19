"""MCP tool for listing RAM metric history."""

from fastmcp import Context, FastMCP

from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.shared import MachineId, Offset, OptionalDate, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineMetricRead

from ._shared import metric_history_envelope


def register(mcp: FastMCP) -> None:
    """Register the machine_ram_metric_history_list tool."""

    @mcp.tool(
        name="machine_ram_metric_history_list",
        title="List Machine RAM Metric History",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_ram_metric_history_list(
        ctx: Context,
        machine_id: MachineId,
        start: OptionalDate = None,
        end: OptionalDate = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineMetricRead]]:
        """List RAM metric history for one machine."""

        return await metric_history_envelope(
            ctx,
            machine_id=machine_id,
            metric_type="ram",
            start=start,
            end=end,
            offset=offset,
            page_size=page_size,
            tool_name="machine_ram_metric_history_list",
            message="Machine RAM metric history listed.",
        )


__all__ = ["register"]
