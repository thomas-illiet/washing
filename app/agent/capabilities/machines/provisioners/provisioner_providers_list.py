"""Capability for listing providers attached to one provisioner."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProvisionerProvidersListArgs(PaginationArgs):
    """Arguments for provisioner_providers_list."""

    provisioner_id: int = Field(gt=0, description="Provisioner id returned by provisioner_list.")


async def provisioner_providers_list(
    context: AgentCapabilityContext,
    provisioner_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List metric providers attached to one provisioner."""
    client = context.client()
    return await envelope(
        "Provisioner providers listed.",
        lambda: product_api.list_provisioner_providers(client, provisioner_id, offset=offset, limit=page_size),
        tool_name="provisioner_providers_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provisioner_providers_list",
    "List metric providers attached to one provisioner.",
    ProvisionerProvidersListArgs,
    provisioner_providers_list,
    category="machines",
    subcategory="provisioners",
)
