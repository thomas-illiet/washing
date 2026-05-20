"""Capability for loading latest machine metrics."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineLatestMetricsGetArgs(CapabilityArgs):
    """Arguments for machine_latest_metrics_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_latest_metrics_get(context: AgentCapabilityContext, machine_id: int) -> dict[str, Any]:
    """Get latest CPU, RAM, and disk metric samples for one machine."""
    client = context.client()
    return await envelope(
        "Machine latest metrics loaded.",
        lambda: product_api.get_machine_latest_metrics(client, machine_id),
        tool_name="machine_latest_metrics_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_latest_metrics_get",
    "Get latest CPU, RAM, and disk metric samples for one machine.",
    MachineLatestMetricsGetArgs,
    machine_latest_metrics_get,
    category="machines",
    subcategory="metrics",
)
