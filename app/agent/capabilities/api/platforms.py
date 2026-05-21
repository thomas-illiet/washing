"""Read-only platform API operations."""

from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def list_platforms(client: AgentProductAPIClient, offset: int = 0, limit: int = 25) -> dict[str, Any]:
    """Read the platform collection endpoint."""
    return await client.get_json("/v1/platforms", {"offset": offset, "limit": limit})


async def get_platform(client: AgentProductAPIClient, platform_id: int) -> dict[str, Any]:
    """Read one platform endpoint."""
    return await client.get_json(f"/v1/platforms/{platform_id}")


async def get_platform_resource_prices(client: AgentProductAPIClient, platform_id: int) -> dict[str, Any]:
    """Read resource prices for one platform."""
    return await client.get_json(f"/v1/platforms/{platform_id}/resource-prices")


async def get_platform_summary(client: AgentProductAPIClient, platform_id: int) -> dict[str, Any]:
    """Read aggregate summary for one platform."""
    return await client.get_json(f"/v1/platforms/{platform_id}/summary")
