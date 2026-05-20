"""Capability for reviewing machine capacity."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.capacity import capacity_from_machine, machine_reclaimable_resources
from app.agent.capabilities.shared.metrics import metric_summary
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineCapacityReviewGetArgs(CapabilityArgs):
    """Arguments for machine_capacity_review_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")
    sample_limit: int = Field(default=200, ge=1, le=200, description="Maximum number of samples to summarize.")


async def machine_capacity_review_get(
    context: AgentCapabilityContext,
    machine_id: int,
    start: date | None = None,
    end: date | None = None,
    sample_limit: int = 200,
) -> dict[str, Any]:
    """Get machine identity, capacity, metrics, flavor history, and optimization."""
    client = context.client()

    async def load_review() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        latest_metrics = await product_api.get_machine_latest_metrics(client, machine_id)
        optimization = await product_api.get_machine_current_optimization(client, machine_id)
        flavor_history = await product_api.list_machine_flavor_history(client, machine_id, limit=25)
        summaries = {
            scope: metric_summary(
                await product_api.list_machine_metric_history(
                    client,
                    machine_id=machine_id,
                    metric_type=scope,
                    start=start,
                    end=end,
                    limit=sample_limit,
                ),
                scope,
            )
            for scope in ("cpu", "ram", "disk")
        }
        return {
            "machine": machine,
            "current_capacity": capacity_from_machine(machine),
            "latest_metrics": latest_metrics,
            "metric_summaries": summaries,
            "flavor_history": {
                "total": flavor_history.get("total", 0),
                "items": flavor_history.get("items", []),
            },
            "current_optimization": optimization,
            "reclaimable_capacity": machine_reclaimable_resources(optimization),
        }

    return await envelope("Machine capacity review loaded.", load_review, tool_name="machine_capacity_review_get")


SPEC = AgentCapabilitySpec(
    "machine_capacity_review_get",
    "Get machine identity, capacity, metrics, flavor history, and optimization.",
    MachineCapacityReviewGetArgs,
    machine_capacity_review_get,
    category="machines",
    subcategory="capacity",
)
