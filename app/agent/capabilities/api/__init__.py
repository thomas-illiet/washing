"""Grouped read-only Washing Machine API operations used by agent capabilities."""

from app.agent.capabilities.api.applications import (
    get_application,
    get_application_optimizations_summary,
    get_application_stats,
    list_application_environments,
    list_application_machine_metric_averages,
    list_application_machines,
    list_application_machines_by_name,
    list_application_optimizations,
    list_application_regions,
    list_applications,
)
from app.agent.capabilities.api.machines import (
    get_machine,
    get_machine_capacity_environment_comparison,
    get_machine_capacity_summary,
    get_machine_current_optimization,
    get_machine_latest_metrics,
    get_machine_metric_average,
    get_machine_optimization,
    list_flavor_history,
    list_machine_flavor_history,
    list_machine_metric_averages,
    list_machine_metric_freshness,
    list_machine_metric_history,
    list_machine_metrics,
    list_machine_optimizations,
    list_machines,
)
from app.agent.capabilities.api.metadata import get_product_version
from app.agent.capabilities.api.platforms import (
    get_platform,
    get_platform_resource_prices,
    get_platform_summary,
    list_platforms,
)
from app.agent.capabilities.api.providers import (
    get_dynatrace_provider,
    get_prometheus_provider,
    get_provider,
    list_provider_machines,
    list_provider_provisioners,
    list_providers,
)
from app.agent.capabilities.api.provisioners import (
    get_capsule_provisioner,
    get_dynatrace_provisioner,
    get_provisioner,
    list_provisioner_machines,
    list_provisioner_providers,
    list_provisioners,
)
