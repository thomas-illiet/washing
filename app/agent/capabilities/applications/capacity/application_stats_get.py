"""Capability for application capacity stats."""

from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


StatsWindowDays = Literal[7, 15, 30]


class ApplicationStatsGetArgs(CapabilityArgs):
    """Arguments for application_stats_get."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")
    window_days: StatsWindowDays = Field(default=7, description="Rolling stats window in days.")


async def application_stats_get(
    context: AgentCapabilityContext,
    application_id: int,
    window_days: int = 7,
) -> dict[str, Any]:
    """Get CPU, RAM, and disk allocation and usage over 7, 15, or 30 days."""
    client = context.client()
    return await envelope(
        "Application stats loaded.",
        lambda: product_api.get_application_stats(client, application_id, window_days),
        tool_name="application_stats_get",
    )


SPEC = AgentCapabilitySpec(
    "application_stats_get",
    "Get application capacity and usage stats.",
    ApplicationStatsGetArgs,
    application_stats_get,
    category="applications",
    subcategory="capacity",
)
