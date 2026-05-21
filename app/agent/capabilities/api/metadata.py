"""Read-only product metadata API operations."""

from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def get_product_version(client: AgentProductAPIClient) -> dict[str, Any]:
    """Read product version metadata."""
    return await client.get_json("/v1/utilities/version")
