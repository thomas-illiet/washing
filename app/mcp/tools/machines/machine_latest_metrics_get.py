"""MCP tool for reading latest machine metrics."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_machine_latest_metrics
from app.mcp.core.shared import MachineId, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineMetricLatestRead


def register(mcp: FastMCP) -> None:
    """Register the machine_latest_metrics_get tool."""

    @mcp.tool(
        name="machine_latest_metrics_get",
        title="Get Machine Latest Metrics",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_latest_metrics_get(
        ctx: Context,
        machine_id: MachineId,
    ) -> MCPEnvelope[MachineMetricLatestRead]:
        """Get latest CPU, RAM, and disk metric samples for one machine."""

        return await envelope(
            "Machine latest metrics loaded.",
            lambda: get_machine_latest_metrics(ctx, machine_id),
            tool_name="machine_latest_metrics_get",
            data_model=MachineMetricLatestRead,
        )


__all__ = ["register"]
