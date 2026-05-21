"""Capability for listing application machines that are decommission candidates."""

from datetime import date
from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import PaginationArgs
from app.agent.capabilities.shared.decommission import decommission_candidate_from_average
from app.agent.capabilities.specs import AgentCapabilitySpec


class ApplicationDecommissionCandidatesListArgs(PaginationArgs):
    """Arguments for application_decommission_candidates_list."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")
    window_days: int = Field(default=30, ge=1, le=3650, description="Rolling CPU window in days.")
    as_of: date | None = Field(default=None, description="Optional inclusive end date for the rolling window.")
    threshold_percent: float = Field(default=5.0, ge=0, le=100, description="CPU average threshold percent.")
    below_threshold_only: bool = Field(
        default=True,
        description="When true, return only machines whose CPU average is below or equal to the threshold.",
    )


async def application_decommission_candidates_list(
    context: AgentCapabilityContext,
    application_id: int,
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
    below_threshold_only: bool = True,
    offset: int = 0,
    page_size: int = 25,
) -> dict[str, Any]:
    """List CPU-only decommission candidates for one application."""
    client = context.client()

    async def load_candidates() -> dict[str, Any]:
        payload = await product_api.list_application_machine_metric_averages(
            client,
            application_id=application_id,
            metric_type="cpu",
            window_days=window_days,
            as_of=as_of,
            threshold_percent=threshold_percent,
            below_threshold_only=below_threshold_only,
            offset=offset,
            limit=page_size,
        )
        return {
            **payload,
            "items": [
                decommission_candidate_from_average(item) if isinstance(item, dict) else item
                for item in payload.get("items", [])
            ],
        }

    return await envelope(
        "Application decommission candidates listed.",
        load_candidates,
        tool_name="application_decommission_candidates_list",
        paginated=True,
    )


SPEC = AgentCapabilitySpec(
    "application_decommission_candidates_list",
    "List CPU-only decommission candidates for one application.",
    ApplicationDecommissionCandidatesListArgs,
    application_decommission_candidates_list,
    category="applications",
    subcategory="capacity",
)
