"""Capability for loading one generic machine metric provider."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProviderGetArgs(CapabilityArgs):
    """Arguments for provider_get."""

    provider_id: int = Field(gt=0, description="Provider id returned by provider_list.")


async def provider_get(context: AgentCapabilityContext, provider_id: int) -> dict[str, Any]:
    """Get one machine metric provider through the generic view."""
    client = context.client()
    return await envelope(
        "Machine provider loaded.",
        lambda: product_api.get_provider(client, provider_id),
        tool_name="provider_get",
    )


SPEC = AgentCapabilitySpec(
    "provider_get",
    "Get one machine metric provider through the generic read-only view.",
    ProviderGetArgs,
    provider_get,
    category="machines",
    subcategory="providers",
)
