"""Read-only application API operations."""

from datetime import date
from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def list_applications(
    client: AgentProductAPIClient,
    q: str | None = None,
    name: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    has_sync_error: bool | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read the application collection endpoint."""
    return await client.get_json(
        "/v1/applications",
        {
            "q": q,
            "name": name,
            "environment": environment,
            "region": region,
            "platform_id": platform_id,
            "has_sync_error": has_sync_error,
            "offset": offset,
            "limit": limit,
        },
    )


async def get_application(client: AgentProductAPIClient, application_id: int) -> dict[str, Any]:
    """Read one application endpoint."""
    return await client.get_json(f"/v1/applications/{application_id}")


async def list_application_regions(
    client: AgentProductAPIClient,
    environment: str | None = None,
    platform_id: int | None = None,
) -> dict[str, Any]:
    """Read available application regions."""
    return await client.get_json(
        "/v1/applications/regions",
        {
            "environment": environment,
            "platform_id": platform_id,
        },
    )


async def list_application_environments(
    client: AgentProductAPIClient,
    region: str | None = None,
    platform_id: int | None = None,
) -> dict[str, Any]:
    """Read available application environments."""
    return await client.get_json(
        "/v1/applications/environments",
        {
            "region": region,
            "platform_id": platform_id,
        },
    )


async def get_application_stats(
    client: AgentProductAPIClient,
    application_id: int,
    window_days: int,
) -> dict[str, Any]:
    """Read application capacity and usage stats."""
    return await client.get_json(
        f"/v1/applications/{application_id}/stats",
        {"window_days": window_days},
    )


async def get_application_optimizations_summary(
    client: AgentProductAPIClient,
    application_id: int,
) -> dict[str, Any]:
    """Read aggregated application optimization recommendations."""
    return await client.get_json(f"/v1/applications/{application_id}/optimizations/summary")


async def list_application_machines(
    client: AgentProductAPIClient,
    application_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machines represented by one application projection row."""
    return await client.get_json(
        f"/v1/applications/{application_id}/machines",
        {"offset": offset, "limit": limit},
    )


async def list_application_machine_metric_averages(
    client: AgentProductAPIClient,
    application_id: int,
    metric_type: str = "cpu",
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
    below_threshold_only: bool = False,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read average metric utilization for application machines."""
    return await client.get_json(
        f"/v1/applications/{application_id}/machines/metrics/averages",
        {
            "type": metric_type,
            "window_days": window_days,
            "as_of": as_of,
            "threshold_percent": threshold_percent,
            "below_threshold_only": below_threshold_only,
            "offset": offset,
            "limit": limit,
        },
    )


async def list_application_machines_by_name(
    client: AgentProductAPIClient,
    name: str,
    environment: str | None = None,
    region: str | None = None,
    platform_id: int | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machines for one application name across optional dimensions."""
    return await client.get_json(
        "/v1/applications/machines",
        {
            "name": name,
            "environment": environment,
            "region": region,
            "platform_id": platform_id,
            "offset": offset,
            "limit": limit,
        },
    )


async def list_application_optimizations(
    client: AgentProductAPIClient,
    application_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read machine optimizations represented by one application projection row."""
    return await client.get_json(
        f"/v1/applications/{application_id}/optimizations",
        {"offset": offset, "limit": limit},
    )
