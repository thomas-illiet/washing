"""Capability for machine flavor timelines."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.capacity import capacity_from_machine
from app.agent.capabilities.shared.common import chronological
from app.agent.capabilities.shared.identity import machine_identity
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineFlavorTimelineGetArgs(CapabilityArgs):
    """Arguments for machine_flavor_timeline_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    page_size: int = Field(default=200, ge=1, le=200, description="Number of flavor events to include.")


async def machine_flavor_timeline_get(
    context: AgentCapabilityContext,
    machine_id: int,
    page_size: int = 200,
) -> dict[str, Any]:
    """Get chronological flavor history for one machine."""
    client = context.client()

    async def load_timeline() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        history = await product_api.list_machine_flavor_history(client, machine_id, limit=page_size)
        return {
            "machine": machine_identity(machine),
            "current_capacity": capacity_from_machine(machine),
            "history_total": history.get("total", 0),
            "events": chronological(history.get("items", []), key="changed_at"),
        }

    return await envelope("Machine flavor timeline loaded.", load_timeline, tool_name="machine_flavor_timeline_get")


SPEC = AgentCapabilitySpec(
    "machine_flavor_timeline_get",
    "Get chronological flavor history for one machine.",
    MachineFlavorTimelineGetArgs,
    machine_flavor_timeline_get,
    category="machines",
    subcategory="flavors",
)
