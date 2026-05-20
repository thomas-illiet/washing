"""Capability for listing machine flavor history."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineFlavorHistoryListArgs(PaginationArgs):
    """Arguments for machine_flavor_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


async def machine_flavor_history_list(
    context: AgentCapabilityContext,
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


SPEC = AgentCapabilitySpec(
    "machine_flavor_history_list",
    "List flavor history for one machine.",
    MachineFlavorHistoryListArgs,
    machine_flavor_history_list,
    category="machines",
    subcategory="flavors",
)
