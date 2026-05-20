"""Capability for metric and flavor timeline review."""

from datetime import date
from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.common import chronological, date_iso
from app.agent.capabilities.shared.identity import machine_identity
from app.agent.capabilities.shared.metrics import metric_timeline
from app.agent.capabilities.specs import AgentCapabilitySpec


MetricScope = Literal["cpu", "ram", "disk"]


class MachineMetricAndFlavorTimelineGetArgs(CapabilityArgs):
    """Arguments for machine_metric_and_flavor_timeline_get."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    metric_type: MetricScope | None = Field(default=None, description="Optional metric scope.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")
    page_size: int = Field(default=50, ge=1, le=200, description="Number of records per metric/flavor query.")


async def machine_metric_and_flavor_timeline_get(
    context: AgentCapabilityContext,
    machine_id: int,
    metric_type: str | None = None,
    start: date | None = None,
    end: date | None = None,
    page_size: int = 50,
) -> dict[str, Any]:
    """Get metric history alongside flavor changes for one machine."""
    client = context.client()

    async def load_timeline() -> dict[str, Any]:
        machine = await product_api.get_machine(client, machine_id)
        flavor_history = await product_api.list_machine_flavor_history(client, machine_id, limit=page_size)
        scopes = [metric_type] if metric_type else ["cpu", "ram", "disk"]
        metrics = {
            scope: metric_timeline(
                await product_api.list_machine_metric_history(
                    client,
                    machine_id=machine_id,
                    metric_type=scope,
                    start=start,
                    end=end,
                    limit=page_size,
                )
            )
            for scope in scopes
        }
        return {
            "machine": machine_identity(machine),
            "period": {"start": date_iso(start), "end": date_iso(end)},
            "flavor_events": chronological(flavor_history.get("items", []), key="changed_at"),
            "metrics": metrics,
        }

    return await envelope(
        "Machine metric and flavor timeline loaded.",
        load_timeline,
        tool_name="machine_metric_and_flavor_timeline_get",
    )


SPEC = AgentCapabilitySpec(
    "machine_metric_and_flavor_timeline_get",
    "Get metric history alongside flavor changes for one machine.",
    MachineMetricAndFlavorTimelineGetArgs,
    machine_metric_and_flavor_timeline_get,
    category="machines",
    subcategory="metrics",
)
