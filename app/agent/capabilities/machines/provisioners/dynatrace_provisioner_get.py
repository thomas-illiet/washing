"""Capability for loading one Dynatrace provisioner."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class DynatraceProvisionerGetArgs(CapabilityArgs):
    """Arguments for dynatrace_provisioner_get."""

    provisioner_id: int = Field(gt=0, description="Dynatrace provisioner id returned by provisioner_list.")


async def dynatrace_provisioner_get(context: AgentCapabilityContext, provisioner_id: int) -> dict[str, Any]:
    """Get one Dynatrace provisioner typed view."""
    client = context.client()
    return await envelope(
        "Dynatrace provisioner loaded.",
        lambda: product_api.get_dynatrace_provisioner(client, provisioner_id),
        tool_name="dynatrace_provisioner_get",
    )


SPEC = AgentCapabilitySpec(
    "dynatrace_provisioner_get",
    "Get one Dynatrace provisioner typed read-only view.",
    DynatraceProvisionerGetArgs,
    dynatrace_provisioner_get,
    category="machines",
    subcategory="provisioners",
)
