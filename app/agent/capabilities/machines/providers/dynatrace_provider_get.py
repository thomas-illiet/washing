"""Capability for loading one Dynatrace provider."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class DynatraceProviderGetArgs(CapabilityArgs):
    """Arguments for dynatrace_provider_get."""

    provider_id: int = Field(gt=0, description="Dynatrace provider id returned by provider_list.")


async def dynatrace_provider_get(context: AgentCapabilityContext, provider_id: int) -> dict[str, Any]:
    """Get one Dynatrace provider typed view."""
    client = context.client()
    return await envelope(
        "Dynatrace provider loaded.",
        lambda: product_api.get_dynatrace_provider(client, provider_id),
        tool_name="dynatrace_provider_get",
    )


SPEC = AgentCapabilitySpec(
    "dynatrace_provider_get",
    "Get one Dynatrace provider typed read-only view.",
    DynatraceProviderGetArgs,
    dynatrace_provider_get,
    category="machines",
    subcategory="providers",
)
