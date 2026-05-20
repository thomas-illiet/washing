"""Capability for calculating machine reclaimable capacity."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.capacity import capacity_from_machine, machine_reclaimable_resources
from app.agent.capabilities.shared.identity import machine_identity
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineReclaimableCapacityGetArgs(CapabilityArgs):
    """Arguments for machine_reclaimable_capacity_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_reclaimable_capacity_get(context: AgentCapabilityContext, machine_id: int) -> dict[str, Any]:
    """Calculate CPU and RAM reclaimable capacity for one machine."""
    client = context.client()

    async def load_reclaimable() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        optimization = await product_api.get_machine_current_optimization(client, machine_id)
        return {
            "machine": machine_identity(machine),
            "current_capacity": capacity_from_machine(machine),
            "optimization_status": optimization.get("status") if optimization else None,
            "optimization_action": optimization.get("action") if optimization else None,
            "computed_at": optimization.get("computed_at") if optimization else None,
            "resources": machine_reclaimable_resources(optimization),
        }

    return await envelope(
        "Machine reclaimable capacity calculated.",
        load_reclaimable,
        tool_name="machine_reclaimable_capacity_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_reclaimable_capacity_get",
    "Calculate CPU and RAM reclaimable capacity for one machine.",
    MachineReclaimableCapacityGetArgs,
    machine_reclaimable_capacity_get,
    category="machines",
    subcategory="capacity",
)
