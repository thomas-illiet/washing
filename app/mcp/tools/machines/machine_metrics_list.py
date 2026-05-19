"""MCP tool for listing machine metrics."""

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope, MCPPaginatedData
from app.mcp.core.product_api import list_machine_metrics
from app.mcp.core.shared import MachineId, MetricScope, Offset, OptionalDate, OptionalPositiveInt, PageSize, ReadOnlyToolAnnotations
from internal.contracts.http.resources import MachineMetricRead


def register(mcp: FastMCP) -> None:
    """Register the machine_metrics_list tool."""

    @mcp.tool(
        name="machine_metrics_list",
        title="List Machine Metrics",
        annotations=ReadOnlyToolAnnotations,
        tags={"machines", "metrics"},
    )
    async def machine_metrics_list(
        ctx: Context,
        metric_type: MetricScope,
        platform_id: OptionalPositiveInt = None,
        machine_id: MachineId | None = None,
        start: OptionalDate = None,
        end: OptionalDate = None,
        offset: Offset = 0,
        page_size: PageSize = 25,
    ) -> MCPEnvelope[MCPPaginatedData[MachineMetricRead]]:
        """List metric samples across machines for one metric type."""

        return await envelope(
            "Machine metrics listed.",
            lambda: list_machine_metrics(
                ctx,
                metric_type=metric_type,
                platform_id=platform_id,
                machine_id=machine_id,
                start=start,
                end=end,
                offset=offset,
                limit=page_size,
            ),
            tool_name="machine_metrics_list",
            paginated=True,
            data_model=MCPPaginatedData[MachineMetricRead],
        )


__all__ = ["register"]
