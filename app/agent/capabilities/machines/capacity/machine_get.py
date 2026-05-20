"""Capability for loading machine detail."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineGetArgs(CapabilityArgs):
    """Arguments for machine_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_get(context: AgentCapabilityContext, machine_id: int) -> dict[str, Any]:
    """Get machine detail with latest metrics and current optimization."""
    client = context.client()

    async def load_machine_detail() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        latest_metrics = await product_api.get_machine_latest_metrics(client, machine_id)
        current_optimization = await product_api.get_machine_current_optimization(client, machine_id)
        return {
            "machine": machine,
            "latest_metrics": latest_metrics,
            "current_optimization": current_optimization,
        }

    return await envelope("Machine loaded.", load_machine_detail, tool_name="machine_get")


SPEC = AgentCapabilitySpec(
    "machine_get",
    "Get machine detail with latest metrics and optimization.",
    MachineGetArgs,
    machine_get,
    category="machines",
    subcategory="capacity",
)
