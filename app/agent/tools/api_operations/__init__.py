"""Grouped read-only Washing Machine API operations used by agent tools."""

from app.agent.tools.api_operations.applications import (
    get_application,
    get_application_optimizations_summary,
    get_application_stats,
    list_application_environments,
    list_application_machines,
    list_application_machines_by_name,
    list_application_optimizations,
    list_application_regions,
    list_applications,
)
from app.agent.tools.api_operations.machines import (
    get_machine,
    get_machine_current_optimization,
    get_machine_latest_metrics,
    get_machine_optimization,
    list_machine_flavor_history,
    list_machine_metric_history,
    list_machine_metrics,
    list_machine_optimizations,
    list_machines,
)
from app.agent.tools.api_operations.metadata import get_product_version, get_resource_prices
from app.agent.tools.api_operations.platforms import get_platform, list_platforms

__all__ = [
    "get_application",
    "get_application_optimizations_summary",
    "get_application_stats",
    "get_machine",
    "get_machine_current_optimization",
    "get_machine_latest_metrics",
    "get_machine_optimization",
    "get_platform",
    "get_product_version",
    "get_resource_prices",
    "list_application_environments",
    "list_application_machines",
    "list_application_machines_by_name",
    "list_application_optimizations",
    "list_application_regions",
    "list_applications",
    "list_machine_flavor_history",
    "list_machine_metric_history",
    "list_machine_metrics",
    "list_machine_optimizations",
    "list_machines",
    "list_platforms",
]
