"""MCP tool for listing disk metric history."""

from fastmcp import Context, FastMCP

from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.shared import MachineId, Offset, OptionalDate, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineMetricRead

from ._shared import metric_history_envelope


def register(mcp: FastMCP) -> None:
    """Register the machine_disk_metric_history_list tool."""

    @mcp.tool(
        name="machine_disk_metric_history_list",
        title="List Machine Disk Metric History",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_disk_metric_history_list(
        ctx: Context,
        machine_id: MachineId,
        start: OptionalDate = None,
        end: OptionalDate = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineMetricRead]]:
        """List disk metric history for one machine."""

        return await metric_history_envelope(
            ctx,
            machine_id=machine_id,
            metric_type="disk",
            start=start,
            end=end,
            offset=offset,
            page_size=page_size,
            tool_name="machine_disk_metric_history_list",
            message="Machine disk metric history listed.",
        )


__all__ = ["register"]
