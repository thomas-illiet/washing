"""Read-only machine provisioner API operations."""

from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def list_provisioners(
    client: AgentProductAPIClient,
    platform_id: int | None = None,
    enabled: bool | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machine inventory provisioners."""
    return await client.get_json(
        "/v1/machines/provisioners",
        {
            "platform_id": platform_id,
            "enabled": enabled,
            "offset": offset,
            "limit": limit,
        },
    )


async def get_provisioner(client: AgentProductAPIClient, provisioner_id: int) -> dict[str, Any]:
    """Read one generic provisioner."""
    return await client.get_json(f"/v1/machines/provisioners/{provisioner_id}")


async def get_capsule_provisioner(client: AgentProductAPIClient, provisioner_id: int) -> dict[str, Any]:
    """Read one Capsule provisioner typed view."""
    return await client.get_json(f"/v1/machines/provisioners/{provisioner_id}/capsule")


async def get_dynatrace_provisioner(client: AgentProductAPIClient, provisioner_id: int) -> dict[str, Any]:
    """Read one Dynatrace provisioner typed view."""
    return await client.get_json(f"/v1/machines/provisioners/{provisioner_id}/dynatrace")


async def list_provisioner_machines(
    client: AgentProductAPIClient,
    provisioner_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machines discovered by one provisioner."""
    return await client.get_json(
        f"/v1/machines/provisioners/{provisioner_id}/machines",
        {"offset": offset, "limit": limit},
    )


async def list_provisioner_providers(
    client: AgentProductAPIClient,
    provisioner_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read metric providers attached to one provisioner."""
    return await client.get_json(
        f"/v1/machines/provisioners/{provisioner_id}/providers",
        {"offset": offset, "limit": limit},
    )
