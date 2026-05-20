"""Capability for calculating application reclaimable capacity."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.application import application_resource_reclaimable
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationReclaimableCapacityGetArgs(CapabilityArgs):
    """Arguments for application_reclaimable_capacity_get."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


async def application_reclaimable_capacity_get(context: AgentCapabilityContext, application_id: int) -> dict[str, Any]:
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


SPEC = AgentCapabilitySpec(
    "application_reclaimable_capacity_get",
    "Calculate CPU and RAM reclaimable capacity for one application.",
    ApplicationReclaimableCapacityGetArgs,
    application_reclaimable_capacity_get,
    category="applications",
    subcategory="capacity",
)
