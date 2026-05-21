"""Capability for loading one Capsule provisioner."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class CapsuleProvisionerGetArgs(CapabilityArgs):
    """Arguments for capsule_provisioner_get."""

    provisioner_id: int = Field(gt=0, description="Capsule provisioner id returned by provisioner_list.")


async def capsule_provisioner_get(context: AgentCapabilityContext, provisioner_id: int) -> dict[str, Any]:
    """Get one Capsule provisioner typed view."""
    client = context.client()
    return await envelope(
        "Capsule provisioner loaded.",
        lambda: product_api.get_capsule_provisioner(client, provisioner_id),
        tool_name="capsule_provisioner_get",
    )


SPEC = AgentCapabilitySpec(
    "capsule_provisioner_get",
    "Get one Capsule provisioner typed read-only view.",
    CapsuleProvisionerGetArgs,
    capsule_provisioner_get,
    category="machines",
    subcategory="provisioners",
)
