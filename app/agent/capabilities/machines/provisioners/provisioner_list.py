"""Capability for listing machine inventory provisioners."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class ProvisionerListArgs(PaginationArgs):
    """Arguments for provisioner_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    enabled: bool | None = Field(default=None, description="Optional enabled flag.")


async def provisioner_list(
    context: AgentCapabilityContext,
    platform_id: int | None = None,
    enabled: bool | None = None,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List machine inventory provisioners."""
    client = context.client()
    return await envelope(
        "Machine provisioners listed.",
        lambda: product_api.list_provisioners(
            client,
            platform_id=platform_id,
            enabled=enabled,
            offset=offset,
            limit=page_size,
        ),
        tool_name="provisioner_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "provisioner_list",
    "List machine inventory provisioners with filters.",
    ProvisionerListArgs,
    provisioner_list,
    category="machines",
    subcategory="provisioners",
)
