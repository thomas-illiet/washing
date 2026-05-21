"""Capability for evaluating one machine as a decommission candidate."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.decommission import decommission_candidate_from_average
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineDecommissionCandidateGetArgs(CapabilityArgs):
    """Arguments for machine_decommission_candidate_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    window_days: int = Field(default=30, ge=1, le=3650, description="Rolling CPU window in days.")
    as_of: date | None = Field(default=None, description="Optional inclusive end date for the rolling window.")
    threshold_percent: float = Field(default=5.0, ge=0, le=100, description="CPU average threshold percent.")


async def machine_decommission_candidate_get(
    context: AgentCapabilityContext,
    machine_id: int,
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
) -> dict[str, Any]:
    """Evaluate whether one machine is a CPU-only decommission candidate."""
    client = context.client()

    async def load_candidate() -> dict[str, Any]:
        average = await product_api.get_machine_metric_average(
            client,
            machine_id=machine_id,
            metric_type="cpu",
            window_days=window_days,
            as_of=as_of,
            threshold_percent=threshold_percent,
        )
        return decommission_candidate_from_average(average)

    return await envelope(
        "Machine decommission candidate evaluated.",
        load_candidate,
        tool_name="machine_decommission_candidate_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_decommission_candidate_get",
    "Evaluate whether one machine is a CPU-only decommission candidate.",
    MachineDecommissionCandidateGetArgs,
    machine_decommission_candidate_get,
    category="machines",
    subcategory="capacity",
)
