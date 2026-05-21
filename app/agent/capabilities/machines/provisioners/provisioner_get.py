"""Capability for loading one generic provisioner."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProvisionerGetArgs(CapabilityArgs):
    """Arguments for provisioner_get."""

    provisioner_id: int = Field(gt=0, description="Provisioner id returned by provisioner_list.")


async def provisioner_get(context: AgentCapabilityContext, provisioner_id: int) -> dict[str, Any]:
    """Get one machine inventory provisioner through the generic view."""
    client = context.client()
    return await envelope(
        "Machine provisioner loaded.",
        lambda: product_api.get_provisioner(client, provisioner_id),
        tool_name="provisioner_get",
    )


SPEC = AgentCapabilitySpec(
    "provisioner_get",
    "Get one machine inventory provisioner through the generic read-only view.",
    ProvisionerGetArgs,
    provisioner_get,
    category="machines",
    subcategory="provisioners",
)
