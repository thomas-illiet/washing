"""MCP tool for application capacity reviews."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import (
    get_application,
    get_application_optimizations_summary,
    get_application_stats,
    list_application_machines,
)
from app.mcp.core.shared import ApplicationId, PageSize, ReadOnlyToolAnnotations, StatsWindowDays

from ._shared import paginated_preview


def register(mcp: FastMCP) -> None:
    """Register the application_capacity_review_get tool."""

    @mcp.tool(
        name="application_capacity_review_get",
        title="Get Application Capacity Review",
        annotations=ReadOnlyToolAnnotations,
        tags={"applications", "metrics", "optimizations"},
    )
    async def application_capacity_review_get(
        ctx: Context,
        application_id: ApplicationId,
        window_days: StatsWindowDays = 7,
        machine_page_size: PageSize = 25,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Get application detail, stats, machines, and optimization summary."""

        async def load_review() -> dict[str, Any]:
            application = await get_application(ctx, application_id)
            stats = await get_application_stats(ctx, application_id, window_days)
            optimizations = await get_application_optimizations_summary(ctx, application_id)
            machines = await list_application_machines(ctx, application_id, limit=machine_page_size)
            return {
                "application": application,
                "window_days": window_days,
                "stats": stats,
                "optimizations": optimizations,
                "machines": paginated_preview(machines),
            }

        return await envelope(
            "Application capacity review loaded.",
            load_review,
            tool_name="application_capacity_review_get",
        )


__all__ = ["register"]
