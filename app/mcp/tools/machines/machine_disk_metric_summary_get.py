"""MCP tool for summarizing disk metric history."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.models import MCPEnvelope
from app.mcp.core.shared import MachineId, OptionalDate, PageSize, ReadOnlyToolAnnotations

from ._shared import metric_summary_envelope


def register(mcp: FastMCP) -> None:
    """Register the machine_disk_metric_summary_get tool."""

    @mcp.tool(
        name="machine_disk_metric_summary_get",
        title="Get Machine Disk Metric Summary",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_disk_metric_summary_get(
        ctx: Context,
        machine_id: MachineId,
        start: OptionalDate = None,
        end: OptionalDate = None,
        sample_limit: PageSize = 200,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Summarize disk metric history for one machine."""

        return await metric_summary_envelope(
            ctx,
            machine_id=machine_id,
            metric_type="disk",
            start=start,
            end=end,
            sample_limit=sample_limit,
            tool_name="machine_disk_metric_summary_get",
            message="Machine disk metric summary loaded.",
        )


__all__ = ["register"]
