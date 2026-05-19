"""Machine metric timeline tools."""

from datetime import date
from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineGetArgs, MachineMetricAndFlavorTimelineArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.machine_tools.support.common import chronological, date_iso
from app.agent.tools.machine_tools.support.identity import machine_identity
from app.agent.tools.machine_tools.support.metrics import metric_timeline
from app.agent.tools.specs import AgentToolSpec


async def machine_metric_and_flavor_timeline_get(
    context: AgentToolContext,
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


async def machine_latest_metrics_get(context: AgentToolContext, machine_id: int) -> dict[str, Any]:
    """Get latest CPU, RAM, and disk metric samples for one machine."""
    client = context.client()
    return await envelope(
        "Machine latest metrics loaded.",
        lambda: product_api.get_machine_latest_metrics(client, machine_id),
        tool_name="machine_latest_metrics_get",
    )


def specs() -> list[AgentToolSpec]:
    """Return machine metric timeline tool specs."""
    return [
        AgentToolSpec(
            "machine_metric_and_flavor_timeline_get",
            "Get metric history alongside flavor changes for one machine.",
            MachineMetricAndFlavorTimelineArgs,
            machine_metric_and_flavor_timeline_get,
        ),
        AgentToolSpec(
            "machine_latest_metrics_get",
            "Get latest CPU, RAM, and disk metric samples for one machine.",
            MachineGetArgs,
            machine_latest_metrics_get,
        ),
    ]
