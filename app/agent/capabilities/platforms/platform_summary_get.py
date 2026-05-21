"""Capability for loading a platform aggregate summary."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


class PlatformSummaryGetArgs(CapabilityArgs):
    """Arguments for platform_summary_get."""

    platform_id: int = Field(gt=0, description="Platform id returned by platform_list.")


async def platform_summary_get(context: AgentCapabilityContext, platform_id: int) -> dict[str, object]:
    """Get aggregate inventory, connector, and optimization counts for one platform."""
    client = context.client()
    return await envelope(
        "Platform summary loaded.",
        lambda: product_api.get_platform_summary(client, platform_id),
        tool_name="platform_summary_get",
    )


SPEC = AgentCapabilitySpec(
    "platform_summary_get",
    "Get aggregate inventory, connector, and optimization counts for one platform.",
    PlatformSummaryGetArgs,
    platform_summary_get,
    category="platforms",
)
