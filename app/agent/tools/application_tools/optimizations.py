"""Application optimization tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import ApplicationOptimizationSummaryArgs, ApplicationOptimizationsListArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.specs import AgentToolSpec


async def application_optimizations_list(
    context: AgentToolContext,
    application_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List current machine optimizations represented by one application."""
    client = context.client()
    return await envelope(
        "Application machine optimizations listed.",
        lambda: product_api.list_application_optimizations(client, application_id, offset=offset, limit=page_size),
        tool_name="application_optimizations_list",
        paginated=True,
    )


async def application_optimization_summary_get(context: AgentToolContext, application_id: int) -> dict[str, Any]:
    """Get aggregated CPU, RAM, and disk optimization recommendations for an application."""
    client = context.client()
    return await envelope(
        "Application optimization summary loaded.",
        lambda: product_api.get_application_optimizations_summary(client, application_id),
        tool_name="application_optimization_summary_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return application optimization tool specs."""
    return [
        AgentToolSpec(
            "application_optimizations_list",
            "List machine optimizations for one application.",
            ApplicationOptimizationsListArgs,
            application_optimizations_list,
        ),
        AgentToolSpec(
            "application_optimization_summary_get",
            "Get aggregated CPU, RAM, and disk optimization recommendations for one application.",
            ApplicationOptimizationSummaryArgs,
            application_optimization_summary_get,
        ),
    ]
