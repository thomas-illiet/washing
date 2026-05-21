"""Capability for listing machines discovered by one provisioner."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProvisionerMachinesListArgs(PaginationArgs):
    """Arguments for provisioner_machines_list."""

    provisioner_id: int = Field(gt=0, description="Provisioner id returned by provisioner_list.")


async def provisioner_machines_list(
    context: AgentCapabilityContext,
    provisioner_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines discovered by one provisioner."""
    client = context.client()
    return await envelope(
        "Provisioner machines listed.",
        lambda: product_api.list_provisioner_machines(client, provisioner_id, offset=offset, limit=page_size),
        tool_name="provisioner_machines_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provisioner_machines_list",
    "List machines discovered by one provisioner.",
    ProvisionerMachinesListArgs,
    provisioner_machines_list,
    category="machines",
    subcategory="provisioners",
)
