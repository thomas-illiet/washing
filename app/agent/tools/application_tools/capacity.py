"""Application capacity and reclaimable capacity tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.application_tools.helpers import (
    application_resource_reclaimable,
    paginated_preview,
    with_machine_display_names,
)
from app.agent.tools.args import ApplicationCapacityReviewArgs, ApplicationReclaimableCapacityArgs, ApplicationStatsArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def application_stats_get(
    context: AgentToolContext,
    application_id: int,
    window_days: int = 7,
) -> dict[str, Any]:
    """Get CPU, RAM, and disk allocation and usage over 7, 15, or 30 days."""
    client = context.client()
    return await envelope(
        "Application stats loaded.",
        lambda: product_api.get_application_stats(client, application_id, window_days),
        tool_name="application_stats_get",
    )


async def application_capacity_review_get(
    context: AgentToolContext,
    application_id: int,
    window_days: int = 7,
    machine_page_size: int = 25,
) -> dict[str, Any]:
    """Get application detail, stats, machines, and optimization summary."""
    client = context.client()

    async def load_review() -> dict[str, Any]:
        application = await product_api.get_application(client, application_id)
        stats = await product_api.get_application_stats(client, application_id, window_days)
        optimizations = await product_api.get_application_optimizations_summary(client, application_id)
        machines = await product_api.list_application_machines(client, application_id, limit=machine_page_size)
        return {
            "application": application,
            "window_days": window_days,
            "stats": stats,
            "optimizations": optimizations,
            "machines": paginated_preview(with_machine_display_names(machines)),
        }

    return await envelope(
        "Application capacity review loaded.",
        load_review,
        tool_name="application_capacity_review_get",
    )


async def application_reclaimable_capacity_get(context: AgentToolContext, application_id: int) -> dict[str, Any]:
    """Calculate CPU and RAM reclaimable capacity for one application."""
    client = context.client()

    async def load_reclaimable() -> dict[str, Any]:
        summary = await product_api.get_application_optimizations_summary(client, application_id)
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


def specs() -> list[AgentToolSpec]:
    """Return application capacity tool specs."""
    return [
        AgentToolSpec("application_stats_get", "Get application capacity and usage stats.", ApplicationStatsArgs, application_stats_get),
        AgentToolSpec(
            "application_capacity_review_get",
            "Get application detail, stats, machines, and optimization summary.",
            ApplicationCapacityReviewArgs,
            application_capacity_review_get,
        ),
        AgentToolSpec(
            "application_reclaimable_capacity_get",
            "Calculate CPU and RAM reclaimable capacity for one application.",
            ApplicationReclaimableCapacityArgs,
            application_reclaimable_capacity_get,
        ),
    ]
