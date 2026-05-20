"""Capability for resolving machine identity."""

from typing import Any

from pydantic import Field

from app.agent.capabilities import api as product_api
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.envelope import envelope
from app.agent.capabilities.shared.args import CapabilityArgs
from app.agent.capabilities.shared.identity import resolution_label
from app.agent.capabilities.specs import AgentCapabilitySpec


class MachineIdentityResolveArgs(CapabilityArgs):
    """Arguments for machine_identity_resolve."""

    query: str = Field(description="Hostname, external id, or free-text machine search term.")
    hostname: str | None = Field(default=None, description="Optional hostname override.")
    external_id: str | None = Field(default=None, description="Optional external id override.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    page_size: int = Field(default=25, ge=1, le=200, description="Number of candidates per search.")


async def machine_identity_resolve(
    context: AgentCapabilityContext,
    query: str,
    hostname: str | None = None,
    external_id: str | None = None,
    platform_id: int | None = None,
    environment: str | None = None,
    region: str | None = None,
    page_size: int = 25,
) -> dict[str, Any]:
    """Resolve a hostname, external id, or free-text query into machine candidates."""
    client = context.client()

    async def load_resolution() -> dict[str, Any]:
        searches = [
            (
                "hostname",
                await product_api.list_machines(
                    client,
                    hostname=hostname or query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
            (
                "external_id",
                await product_api.list_machines(
                    client,
                    external_id=external_id or query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
            (
                "free_text",
                await product_api.list_machines(
                    client,
                    q=query,
                    platform_id=platform_id,
                    environment=environment,
                    region=region,
                    limit=page_size,
                ),
            ),
        ]
        candidates_by_id: dict[int, dict[str, Any]] = {}
        for _search_name, payload in searches:
            for item in payload.get("items", []):
                item_id = int(item["id"])
                candidates_by_id.setdefault(item_id, item)
        candidates = list(candidates_by_id.values())
        return {
            "query": query,
            "candidate_count": len(candidates),
            "resolution": resolution_label(len(candidates)),
            "candidates": candidates,
            "search_totals": {name: payload.get("total", 0) for name, payload in searches},
        }

    return await envelope("Machine identity resolved.", load_resolution, tool_name="machine_identity_resolve")


SPEC = AgentCapabilitySpec(
    "machine_identity_resolve",
    "Resolve a hostname, external id, or free-text query into machine candidates.",
    MachineIdentityResolveArgs,
    machine_identity_resolve,
    category="machines",
    subcategory="inventory",
)
