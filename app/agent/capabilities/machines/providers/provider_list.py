"""Capability for listing machine metric providers."""

from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


MetricScope = Literal["cpu", "ram", "disk"]


class ProviderListArgs(PaginationArgs):
    """Arguments for provider_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    scope: MetricScope | None = Field(default=None, description="Optional metric scope.")
    enabled: bool | None = Field(default=None, description="Optional enabled flag.")


async def provider_list(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    scope: MetricScope | None = None,
    enabled: bool | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machine metric providers."""
    client = context.client()
    return await envelope(
        "Machine providers listed.",
        lambda: product_api.list_providers(
            client,
            platform_id=platform_id,
            scope=scope,
            enabled=enabled,
            offset=offset,
            limit=page_size,
        ),
        tool_name="provider_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provider_list",
    "List machine metric providers with filters.",
    ProviderListArgs,
    provider_list,
    category="machines",
    subcategory="providers",
)
