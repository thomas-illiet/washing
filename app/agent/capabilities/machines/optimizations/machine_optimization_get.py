"""Capability for loading one machine optimization."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineOptimizationGetArgs(CapabilityArgs):
    """Arguments for machine_optimization_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_optimization_get(context: AgentCapabilityContext, machine_id: int) -> dict[str, Any]:
    """Get current optimization for one machine."""
    client = context.client()
    return await envelope(
        "Machine optimization loaded.",
        lambda: product_api.get_machine_optimization(client, machine_id),
        tool_name="machine_optimization_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_optimization_get",
    "Get current optimization for one machine.",
    MachineOptimizationGetArgs,
    machine_optimization_get,
    category="machines",
    subcategory="optimizations",
)
