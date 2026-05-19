"""MCP tool for application reclaimable capacity."""

from typing import Any

from fastmcp import Context, FastMCP

from app.mcp.core.envelope import envelope
from app.mcp.core.models import MCPEnvelope
from app.mcp.core.product_api import get_application_optimizations_summary
from app.mcp.core.shared import ApplicationId, ReadOnlyToolAnnotations

from ._shared import application_resource_reclaimable


def register(mcp: FastMCP) -> None:
    """Register the application_reclaimable_capacity_get tool."""

    @mcp.tool(
        name="application_reclaimable_capacity_get",
        title="Get Application Reclaimable Capacity",
        annotations=ReadOnlyToolAnnotations,
        tags={"applications", "optimizations"},
    )
    async def application_reclaimable_capacity_get(
        ctx: Context,
        application_id: ApplicationId,
    ) -> MCPEnvelope[dict[str, Any]]:
        """Calculate CPU and RAM reclaimable capacity for one application."""

        async def load_reclaimable() -> dict[str, Any]:
            summary = await get_application_optimizations_summary(ctx, application_id)
            resources = summary.get("resources", {})
            return {
                "application": summary.get("application"),
                "machine_count": summary.get("machine_count"),
                "optimization_count": summary.get("optimization_count"),
                "confidence": summary.get("confidence"),
                "confidence_score": summary.get("confidence_score"),
                "justification": summary.get("justification"),
                "resources": {
                    scope: application_resource_reclaimable(resources.get(scope, {}))
                    for scope in ("cpu", "ram")
                },
            }

        return await envelope(
            "Application reclaimable capacity calculated.",
            load_reclaimable,
            tool_name="application_reclaimable_capacity_get",
        )


__all__ = ["register"]
