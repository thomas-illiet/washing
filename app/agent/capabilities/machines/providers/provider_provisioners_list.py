"""Capability for listing provisioners attached to one provider."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProviderProvisionersListArgs(PaginationArgs):
    """Arguments for provider_provisioners_list."""

    provider_id: int = Field(gt=0, description="Provider id returned by provider_list.")


async def provider_provisioners_list(
    context: AgentCapabilityContext,
    provider_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List provisioners attached to one metric provider."""
    client = context.client()
    return await envelope(
        "Provider provisioners listed.",
        lambda: product_api.list_provider_provisioners(client, provider_id, offset=offset, limit=page_size),
        tool_name="provider_provisioners_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provider_provisioners_list",
    "List provisioners attached to one metric provider.",
    ProviderProvisionersListArgs,
    provider_provisioners_list,
    category="machines",
    subcategory="providers",
)
