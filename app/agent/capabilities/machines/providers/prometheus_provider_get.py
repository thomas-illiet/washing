"""Capability for loading one Prometheus provider."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class PrometheusProviderGetArgs(CapabilityArgs):
    """Arguments for prometheus_provider_get."""

    provider_id: int = Field(gt=0, description="Prometheus provider id returned by provider_list.")


async def prometheus_provider_get(context: AgentCapabilityContext, provider_id: int) -> dict[str, Any]:
    """Get one Prometheus provider typed view."""
    client = context.client()
    return await envelope(
        "Prometheus provider loaded.",
        lambda: product_api.get_prometheus_provider(client, provider_id),
        tool_name="prometheus_provider_get",
    )


SPEC = AgentCapabilitySpec(
    "prometheus_provider_get",
    "Get one Prometheus provider typed read-only view.",
    PrometheusProviderGetArgs,
    prometheus_provider_get,
    category="machines",
    subcategory="providers",
)
