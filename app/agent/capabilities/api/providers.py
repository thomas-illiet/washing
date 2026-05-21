"""Read-only machine provider API operations."""

from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def list_providers(
    client: AgentProductAPIClient,
    platform_id: int | None = None,
    scope: str | None = None,
    enabled: bool | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machine metric providers."""
    return await client.get_json(
        "/v1/machines/providers",
        {
            "platform_id": platform_id,
            "scope": scope,
            "enabled": enabled,
            "offset": offset,
            "limit": limit,
        },
    )


async def get_provider(client: AgentProductAPIClient, provider_id: int) -> dict[str, Any]:
    """Read one generic provider."""
    return await client.get_json(f"/v1/machines/providers/{provider_id}")


async def get_prometheus_provider(client: AgentProductAPIClient, provider_id: int) -> dict[str, Any]:
    """Read one Prometheus provider typed view."""
    return await client.get_json(f"/v1/machines/providers/{provider_id}/prometheus")


async def get_dynatrace_provider(client: AgentProductAPIClient, provider_id: int) -> dict[str, Any]:
    """Read one Dynatrace provider typed view."""
    return await client.get_json(f"/v1/machines/providers/{provider_id}/dynatrace")


async def list_provider_machines(
    client: AgentProductAPIClient,
    provider_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machines visible to one provider."""
    return await client.get_json(
        f"/v1/machines/providers/{provider_id}/machines",
        {"offset": offset, "limit": limit},
    )


async def list_provider_provisioners(
    client: AgentProductAPIClient,
    provider_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read provisioners attached to one provider."""
    return await client.get_json(
        f"/v1/machines/providers/{provider_id}/provisioners",
        {"offset": offset, "limit": limit},
    )
