"""Read-only machine API operations."""

from datetime import date
from typing import Any

from app.agent.capabilities.client import AgentProductAPIClient


async def list_machines(
    client: AgentProductAPIClient,
    q: str | None = None,
    platform_id: int | None = None,
    application_id: int | None = None,
    application_name: str | None = None,
    application: str | None = None,
    source_provisioner_id: int | None = None,
    hostname: str | None = None,
    external_id: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read the machine collection endpoint."""
    return await client.get_json(
        "/v1/machines",
        {
            "q": q,
            "platform_id": platform_id,
            "application_id": application_id,
            "application_name": application_name,
            "application": application,
            "source_provisioner_id": source_provisioner_id,
            "hostname": hostname,
            "external_id": external_id,
            "environment": environment,
            "region": region,
            "offset": offset,
            "limit": limit,
        },
    )


async def get_machine(client: AgentProductAPIClient, machine_id: int) -> dict[str, Any]:
    """Read one machine endpoint."""
    return await client.get_json(f"/v1/machines/{machine_id}")


async def get_machine_latest_metrics(client: AgentProductAPIClient, machine_id: int) -> dict[str, Any]:
    """Read the latest metrics for one machine."""
    return await client.get_json(f"/v1/machines/{machine_id}/metrics/latest")


async def get_machine_metric_average(
    client: AgentProductAPIClient,
    machine_id: int,
    metric_type: str = "cpu",
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
) -> dict[str, Any]:
    """Read average metric utilization for one machine."""
    return await client.get_json(
        f"/v1/machines/{machine_id}/metrics/average",
        {
            "type": metric_type,
            "window_days": window_days,
            "as_of": as_of,
            "threshold_percent": threshold_percent,
        },
    )


async def get_machine_current_optimization(
    client: AgentProductAPIClient,
    machine_id: int,
) -> dict[str, Any] | None:
    """Read the current optimization for one machine, returning None when absent."""
    return await client.get_optional_json(f"/v1/machines/{machine_id}/optimizations")


async def get_machine_optimization(client: AgentProductAPIClient, machine_id: int) -> dict[str, Any]:
    """Read the current optimization for one machine."""
    return await client.get_json(f"/v1/machines/{machine_id}/optimizations")


async def list_machine_flavor_history(
    client: AgentProductAPIClient,
    machine_id: int,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read flavor history for one machine."""
    return await client.get_json(
        f"/v1/machines/{machine_id}/flavor-history",
        {"offset": offset, "limit": limit},
    )


async def list_machine_metric_history(
    client: AgentProductAPIClient,
    machine_id: int,
    metric_type: str,
    provider_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read metric history for one machine and one metric scope."""
    return await client.get_json(
        f"/v1/machines/{machine_id}/metrics",
        {
            "type": metric_type,
            "provider_id": provider_id,
            "start": start,
            "end": end,
            "offset": offset,
            "limit": limit,
        },
    )


async def list_machine_metrics(
    client: AgentProductAPIClient,
    metric_type: str,
    platform_id: int | None = None,
    provider_id: int | None = None,
    provisioner_id: int | None = None,
    machine_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read metric samples across machines for one metric scope."""
    return await client.get_json(
        "/v1/machines/metrics",
        {
            "type": metric_type,
            "platform_id": platform_id,
            "provider_id": provider_id,
            "provisioner_id": provisioner_id,
            "machine_id": machine_id,
            "start": start,
            "end": end,
            "offset": offset,
            "limit": limit,
        },
    )


async def list_machine_optimizations(
    client: AgentProductAPIClient,
    platform_id: int | None = None,
    machine_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    status: str | None = None,
    action: str | None = None,
    offset: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    """Read current machine optimizations with optional filters."""
    return await client.get_json(
        "/v1/machines/optimizations",
        {
            "platform_id": platform_id,
            "machine_id": machine_id,
            "application": application,
            "environment": environment,
            "region": region,
            "status": status,
            "action": action,
            "offset": offset,
            "limit": limit,
        },
    )
