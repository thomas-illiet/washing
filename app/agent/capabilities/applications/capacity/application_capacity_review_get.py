"""Capability for reviewing application capacity."""

from typing import Any, Literal

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.application import paginated_preview, with_machine_display_names
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.specs import AgentCapabilitySpec


StatsWindowDays = Literal[7, 15, 30]


class ApplicationCapacityReviewGetArgs(CapabilityArgs):
    """Arguments for application_capacity_review_get."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")
    window_days: StatsWindowDays = Field(default=7, description="Rolling stats window in days.")
    machine_page_size: int = Field(default=25, ge=1, le=200, description="Number of machines to include.")


async def application_capacity_review_get(
    context: AgentCapabilityContext,
    application_id: int,
    window_days: int = 7,
    machine_page_size: int = 25,
) -> dict[str, Any]:
    """Get application detail, stats, machines, and optimization summary."""
    client = context.client()

    async def load_review() -> dict[str, Any]:
        application = await product_api.get_application(client, application_id)
        stats = await product_api.get_application_stats(client, application_id, window_days)
        optimizations = await product_api.get_application_optimizations_summary(client, application_id)
        machines = await product_api.list_application_machines(client, application_id, limit=machine_page_size)
        return {
            "application": application,
            "window_days": window_days,
            "stats": stats,
            "optimizations": optimizations,
            "machines": paginated_preview(with_machine_display_names(machines)),
        }

    return await envelope(
        "Application capacity review loaded.",
        load_review,
        tool_name="application_capacity_review_get",
    )


SPEC = AgentCapabilitySpec(
    "application_capacity_review_get",
    "Get application detail, stats, machines, and optimization summary.",
    ApplicationCapacityReviewGetArgs,
    application_capacity_review_get,
    category="applications",
    subcategory="capacity",
)
