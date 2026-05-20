"""Capability for loading current machine capacity."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.capacity import capacity_from_machine
from app.agent.capabilities.shared.identity import machine_identity
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineCurrentCapacityGetArgs(CapabilityArgs):
    """Arguments for machine_current_capacity_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_current_capacity_get(context: AgentCapabilityContext, machine_id: int) -> dict[str, Any]:
    """Get current CPU, RAM, and disk allocation for one machine."""
    client = context.client()

    async def load_capacity() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        return {
            "machine": machine_identity(machine),
            "current_capacity": capacity_from_machine(machine),
        }

    return await envelope("Machine current capacity loaded.", load_capacity, tool_name="machine_current_capacity_get")


SPEC = AgentCapabilitySpec(
    "machine_current_capacity_get",
    "Get current CPU, RAM, and disk allocation for one machine.",
    MachineCurrentCapacityGetArgs,
    machine_current_capacity_get,
    category="machines",
    subcategory="capacity",
)
