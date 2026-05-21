"""Capability for listing machines visible to one provider."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProviderMachinesListArgs(PaginationArgs):
    """Arguments for provider_machines_list."""

    provider_id: int = Field(gt=0, description="Provider id returned by provider_list.")


async def provider_machines_list(
    context: AgentCapabilityContext,
    provider_id: int,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machines visible to one metric provider."""
    client = context.client()
    return await envelope(
        "Provider machines listed.",
        lambda: product_api.list_provider_machines(client, provider_id, offset=offset, limit=page_size),
        tool_name="provider_machines_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provider_machines_list",
    "List machines visible to one metric provider.",
    ProviderMachinesListArgs,
    provider_machines_list,
    category="machines",
    subcategory="providers",
)
