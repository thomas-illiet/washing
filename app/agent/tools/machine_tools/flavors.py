"""Machine flavor history tools."""

from typing import Any

from app.agent.tools import api_operations as product_api
from app.agent.tools.args import MachineFlavorHistoryListArgs, MachineFlavorTimelineArgs
from app.agent.tools.context import AgentToolContext
from app.agent.tools.envelope import envelope
from app.agent.tools.machine_tools.support.capacity import capacity_from_machine
from app.agent.tools.machine_tools.support.common import chronological
from app.agent.tools.machine_tools.support.identity import machine_identity
from app.agent.tools.specs import AgentToolSpec


async def machine_flavor_history_list(
    context: AgentToolContext,
    machine_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List flavor history for one machine."""
    client = context.client()
    return await envelope(
        "Machine flavor history listed.",
        lambda: product_api.list_machine_flavor_history(client, machine_id, offset=offset, limit=page_size),
        tool_name="machine_flavor_history_list",
        paginated=True,
    )


async def machine_flavor_timeline_get(
    context: AgentToolContext,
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


def specs() -> list[AgentToolSpec]:
    """Return machine flavor tool specs."""
    return [
        AgentToolSpec(
            "machine_flavor_history_list",
            "List flavor history for one machine.",
            MachineFlavorHistoryListArgs,
            machine_flavor_history_list,
        ),
        AgentToolSpec(
            "machine_flavor_timeline_get",
            "Get chronological flavor history for one machine.",
            MachineFlavorTimelineArgs,
            machine_flavor_timeline_get,
        ),
    ]
