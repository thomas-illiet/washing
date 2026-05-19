"""MCP tool for summarizing CPU metric history."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.models import MCPEnvelope
from app.mcp.core.shared import MachineId, OptionalDate, PageSize, ReadOnlyToolAnnotations

from ._shared import metric_summary_envelope


def register(mcp: FastMCP) -> None:
    """Register the machine_cpu_metric_summary_get tool."""

    @mcp.tool(
        name="machine_cpu_metric_summary_get",
        title="Get Machine CPU Metric Summary",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_cpu_metric_summary_get(
        ctx: Context,
        machine_id: MachineId,
        start: OptionalDate = None,
        end: OptionalDate = None,
        sample_limit: PageSize = 200,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Summarize CPU metric history for one machine."""

        return await metric_summary_envelope(
            ctx,
            machine_id=machine_id,
            metric_type="cpu",
            start=start,
            end=end,
            sample_limit=sample_limit,
            tool_name="machine_cpu_metric_summary_get",
            message="Machine CPU metric summary loaded.",
        )


__all__ = ["register"]
