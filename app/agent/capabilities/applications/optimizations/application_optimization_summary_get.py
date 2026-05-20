"""Capability for application optimization summary."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationOptimizationSummaryGetArgs(CapabilityArgs):
    """Arguments for application_optimization_summary_get."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


async def application_optimization_summary_get(context: AgentCapabilityContext, application_id: int) -> dict[str, Any]:
    """Get aggregated CPU, RAM, and disk optimization recommendations for an application."""
    client = context.client()
    return await envelope(
        "Application optimization summary loaded.",
        lambda: product_api.get_application_optimizations_summary(client, application_id),
        tool_name="application_optimization_summary_get",
    )


SPEC = AgentCapabilitySpec(
    "application_optimization_summary_get",
    "Get aggregated CPU, RAM, and disk optimization recommendations for one application.",
    ApplicationOptimizationSummaryGetArgs,
    application_optimization_summary_get,
    category="applications",
    subcategory="optimizations",
)
