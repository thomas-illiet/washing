"""LangChain StructuredTool registry for the Washing Machine agent."""

from collections.abc import Awaitable, Callable
from typing import Any

from langchain_core.tools import StructuredTool

from app.agent.config import AgentSettings
from app.agent.capabilities.context import AgentCapabilityContext
from app.agent.capabilities.specs import AgentCapabilitySpec
from app.agent.capabilities.metadata.product_version_get import SPEC as PRODUCT_VERSION_GET_SPEC
from app.agent.capabilities.platforms.platform_list import SPEC as PLATFORM_LIST_SPEC
from app.agent.capabilities.platforms.platform_get import SPEC as PLATFORM_GET_SPEC
from app.agent.capabilities.platforms.platform_resource_prices_get import SPEC as PLATFORM_RESOURCE_PRICES_GET_SPEC
from app.agent.capabilities.platforms.platform_summary_get import SPEC as PLATFORM_SUMMARY_GET_SPEC
from app.agent.capabilities.math.math_calculate import SPEC as MATH_CALCULATE_SPEC
from app.agent.capabilities.applications.catalog.application_list import SPEC as APPLICATION_LIST_SPEC
from app.agent.capabilities.applications.catalog.application_search import SPEC as APPLICATION_SEARCH_SPEC
from app.agent.capabilities.applications.catalog.application_get import SPEC as APPLICATION_GET_SPEC
from app.agent.capabilities.applications.catalog.application_regions_list import SPEC as APPLICATION_REGIONS_LIST_SPEC
from app.agent.capabilities.applications.catalog.application_environments_list import SPEC as APPLICATION_ENVIRONMENTS_LIST_SPEC
from app.agent.capabilities.applications.catalog.application_machines_by_name_list import SPEC as APPLICATION_MACHINES_BY_NAME_LIST_SPEC
from app.agent.capabilities.applications.catalog.application_machines_list import SPEC as APPLICATION_MACHINES_LIST_SPEC
from app.agent.capabilities.applications.capacity.application_stats_get import SPEC as APPLICATION_STATS_GET_SPEC
from app.agent.capabilities.applications.optimizations.application_optimizations_list import SPEC as APPLICATION_OPTIMIZATIONS_LIST_SPEC
from app.agent.capabilities.applications.optimizations.application_optimization_summary_get import SPEC as APPLICATION_OPTIMIZATION_SUMMARY_GET_SPEC
from app.agent.capabilities.applications.capacity.application_capacity_review_get import SPEC as APPLICATION_CAPACITY_REVIEW_GET_SPEC
from app.agent.capabilities.applications.capacity.application_reclaimable_capacity_get import SPEC as APPLICATION_RECLAIMABLE_CAPACITY_GET_SPEC
from app.agent.capabilities.applications.capacity.application_decommission_candidates_list import (
    SPEC as APPLICATION_DECOMMISSION_CANDIDATES_LIST_SPEC,
)
from app.agent.capabilities.machines.inventory.machine_list import SPEC as MACHINE_LIST_SPEC
from app.agent.capabilities.machines.inventory.machine_search import SPEC as MACHINE_SEARCH_SPEC
from app.agent.capabilities.machines.capacity.machine_get import SPEC as MACHINE_GET_SPEC
from app.agent.capabilities.machines.inventory.machine_find_by_name import SPEC as MACHINE_FIND_BY_NAME_SPEC
from app.agent.capabilities.machines.inventory.machine_find_by_external_id import SPEC as MACHINE_FIND_BY_EXTERNAL_ID_SPEC
from app.agent.capabilities.machines.inventory.machine_identity_resolve import SPEC as MACHINE_IDENTITY_RESOLVE_SPEC
from app.agent.capabilities.machines.capacity.machine_current_capacity_get import SPEC as MACHINE_CURRENT_CAPACITY_GET_SPEC
from app.agent.capabilities.machines.capacity.machine_reclaimable_capacity_get import SPEC as MACHINE_RECLAIMABLE_CAPACITY_GET_SPEC
from app.agent.capabilities.machines.capacity.machine_capacity_summary_get import SPEC as MACHINE_CAPACITY_SUMMARY_GET_SPEC
from app.agent.capabilities.machines.capacity.machine_capacity_environment_comparison_get import (
    SPEC as MACHINE_CAPACITY_ENVIRONMENT_COMPARISON_GET_SPEC,
)
from app.agent.capabilities.machines.flavors.machine_flavor_changes_list import SPEC as MACHINE_FLAVOR_CHANGES_LIST_SPEC
from app.agent.capabilities.machines.flavors.machine_flavor_history_list import SPEC as MACHINE_FLAVOR_HISTORY_LIST_SPEC
from app.agent.capabilities.machines.flavors.machine_flavor_timeline_get import SPEC as MACHINE_FLAVOR_TIMELINE_GET_SPEC
from app.agent.capabilities.machines.metrics.machine_metric_averages_list import SPEC as MACHINE_METRIC_AVERAGES_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_metric_freshness_list import SPEC as MACHINE_METRIC_FRESHNESS_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_metrics_list import SPEC as MACHINE_METRICS_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_metric_history_list import SPEC as MACHINE_METRIC_HISTORY_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_cpu_metric_history_list import SPEC as MACHINE_CPU_METRIC_HISTORY_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_ram_metric_history_list import SPEC as MACHINE_RAM_METRIC_HISTORY_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_disk_metric_history_list import SPEC as MACHINE_DISK_METRIC_HISTORY_LIST_SPEC
from app.agent.capabilities.machines.metrics.machine_cpu_metric_summary_get import SPEC as MACHINE_CPU_METRIC_SUMMARY_GET_SPEC
from app.agent.capabilities.machines.metrics.machine_ram_metric_summary_get import SPEC as MACHINE_RAM_METRIC_SUMMARY_GET_SPEC
from app.agent.capabilities.machines.metrics.machine_disk_metric_summary_get import SPEC as MACHINE_DISK_METRIC_SUMMARY_GET_SPEC
from app.agent.capabilities.machines.metrics.machine_metric_and_flavor_timeline_get import SPEC as MACHINE_METRIC_AND_FLAVOR_TIMELINE_GET_SPEC
from app.agent.capabilities.machines.metrics.machine_latest_metrics_get import SPEC as MACHINE_LATEST_METRICS_GET_SPEC
from app.agent.capabilities.machines.optimizations.machine_optimizations_list import SPEC as MACHINE_OPTIMIZATIONS_LIST_SPEC
from app.agent.capabilities.machines.optimizations.machine_optimization_get import SPEC as MACHINE_OPTIMIZATION_GET_SPEC
from app.agent.capabilities.machines.capacity.machine_capacity_review_get import SPEC as MACHINE_CAPACITY_REVIEW_GET_SPEC
from app.agent.capabilities.machines.capacity.machine_decommission_candidate_get import (
    SPEC as MACHINE_DECOMMISSION_CANDIDATE_GET_SPEC,
)
from app.agent.capabilities.machines.providers.provider_list import SPEC as PROVIDER_LIST_SPEC
from app.agent.capabilities.machines.providers.provider_get import SPEC as PROVIDER_GET_SPEC
from app.agent.capabilities.machines.providers.prometheus_provider_get import SPEC as PROMETHEUS_PROVIDER_GET_SPEC
from app.agent.capabilities.machines.providers.dynatrace_provider_get import SPEC as DYNATRACE_PROVIDER_GET_SPEC
from app.agent.capabilities.machines.providers.provider_machines_list import SPEC as PROVIDER_MACHINES_LIST_SPEC
from app.agent.capabilities.machines.providers.provider_provisioners_list import SPEC as PROVIDER_PROVISIONERS_LIST_SPEC
from app.agent.capabilities.machines.provisioners.provisioner_list import SPEC as PROVISIONER_LIST_SPEC
from app.agent.capabilities.machines.provisioners.provisioner_get import SPEC as PROVISIONER_GET_SPEC
from app.agent.capabilities.machines.provisioners.capsule_provisioner_get import SPEC as CAPSULE_PROVISIONER_GET_SPEC
from app.agent.capabilities.machines.provisioners.dynatrace_provisioner_get import (
    SPEC as DYNATRACE_PROVISIONER_GET_SPEC,
)
from app.agent.capabilities.machines.provisioners.provisioner_machines_list import (
    SPEC as PROVISIONER_MACHINES_LIST_SPEC,
)
from app.agent.capabilities.machines.provisioners.provisioner_providers_list import (
    SPEC as PROVISIONER_PROVIDERS_LIST_SPEC,
)


def build_agent_tools(settings: AgentSettings, authorization: str | None) -> list[StructuredTool]:
    """Build request-scoped LangChain tools that call the product API directly."""
    context = AgentCapabilityContext(settings=settings, authorization=authorization)
    return [_structured_tool(spec, context) for spec in agent_tool_specs()]


def agent_tool_specs() -> list[AgentCapabilitySpec]:
    """Return every internal agent capability spec in a stable order."""
    return [
        PRODUCT_VERSION_GET_SPEC,
        PLATFORM_LIST_SPEC,
        PLATFORM_GET_SPEC,
        PLATFORM_RESOURCE_PRICES_GET_SPEC,
        PLATFORM_SUMMARY_GET_SPEC,
        MATH_CALCULATE_SPEC,
        APPLICATION_LIST_SPEC,
        APPLICATION_SEARCH_SPEC,
        APPLICATION_GET_SPEC,
        APPLICATION_REGIONS_LIST_SPEC,
        APPLICATION_ENVIRONMENTS_LIST_SPEC,
        APPLICATION_MACHINES_BY_NAME_LIST_SPEC,
        APPLICATION_MACHINES_LIST_SPEC,
        APPLICATION_STATS_GET_SPEC,
        APPLICATION_OPTIMIZATIONS_LIST_SPEC,
        APPLICATION_OPTIMIZATION_SUMMARY_GET_SPEC,
        APPLICATION_CAPACITY_REVIEW_GET_SPEC,
        APPLICATION_RECLAIMABLE_CAPACITY_GET_SPEC,
        APPLICATION_DECOMMISSION_CANDIDATES_LIST_SPEC,
        MACHINE_LIST_SPEC,
        MACHINE_SEARCH_SPEC,
        MACHINE_GET_SPEC,
        MACHINE_FIND_BY_NAME_SPEC,
        MACHINE_FIND_BY_EXTERNAL_ID_SPEC,
        MACHINE_IDENTITY_RESOLVE_SPEC,
        MACHINE_CURRENT_CAPACITY_GET_SPEC,
        MACHINE_RECLAIMABLE_CAPACITY_GET_SPEC,
        MACHINE_CAPACITY_SUMMARY_GET_SPEC,
        MACHINE_CAPACITY_ENVIRONMENT_COMPARISON_GET_SPEC,
        MACHINE_FLAVOR_CHANGES_LIST_SPEC,
        MACHINE_FLAVOR_HISTORY_LIST_SPEC,
        MACHINE_FLAVOR_TIMELINE_GET_SPEC,
        MACHINE_METRIC_AVERAGES_LIST_SPEC,
        MACHINE_METRIC_FRESHNESS_LIST_SPEC,
        MACHINE_METRICS_LIST_SPEC,
        MACHINE_METRIC_HISTORY_LIST_SPEC,
        MACHINE_CPU_METRIC_HISTORY_LIST_SPEC,
        MACHINE_RAM_METRIC_HISTORY_LIST_SPEC,
        MACHINE_DISK_METRIC_HISTORY_LIST_SPEC,
        MACHINE_CPU_METRIC_SUMMARY_GET_SPEC,
        MACHINE_RAM_METRIC_SUMMARY_GET_SPEC,
        MACHINE_DISK_METRIC_SUMMARY_GET_SPEC,
        MACHINE_METRIC_AND_FLAVOR_TIMELINE_GET_SPEC,
        MACHINE_LATEST_METRICS_GET_SPEC,
        MACHINE_OPTIMIZATIONS_LIST_SPEC,
        MACHINE_OPTIMIZATION_GET_SPEC,
        MACHINE_CAPACITY_REVIEW_GET_SPEC,
        MACHINE_DECOMMISSION_CANDIDATE_GET_SPEC,
        PROVIDER_LIST_SPEC,
        PROVIDER_GET_SPEC,
        PROMETHEUS_PROVIDER_GET_SPEC,
        DYNATRACE_PROVIDER_GET_SPEC,
        PROVIDER_MACHINES_LIST_SPEC,
        PROVIDER_PROVISIONERS_LIST_SPEC,
        PROVISIONER_LIST_SPEC,
        PROVISIONER_GET_SPEC,
        CAPSULE_PROVISIONER_GET_SPEC,
        DYNATRACE_PROVISIONER_GET_SPEC,
        PROVISIONER_MACHINES_LIST_SPEC,
        PROVISIONER_PROVIDERS_LIST_SPEC,
    ]


def agent_tool_specs_by_category() -> dict[str, list[AgentCapabilitySpec]]:
    """Return every internal agent capability spec grouped by top-level category."""
    grouped: dict[str, list[AgentCapabilitySpec]] = {}
    for spec in agent_tool_specs():
        grouped.setdefault(spec.category, []).append(spec)
    return grouped


def _structured_tool(spec: AgentCapabilitySpec, context: AgentCapabilityContext) -> StructuredTool:
    """Bind one declarative capability spec to one request context."""
    coroutine = _bind(spec, context)
    return StructuredTool.from_function(
        coroutine=coroutine,
        name=spec.name,
        description=spec.description,
        args_schema=spec.args_schema,
        tags=spec.langchain_tags,
        metadata={
            "category": spec.category,
            "subcategory": spec.subcategory,
            "category_path": spec.category_path,
        },
    )


def _bind(spec: AgentCapabilitySpec, context: AgentCapabilityContext) -> Callable[..., Awaitable[dict[str, Any]]]:
    """Return the coroutine LangChain should call for one tool."""

    async def call(**kwargs: Any) -> dict[str, Any]:
        return await spec.invoke(context, **kwargs)

    call.__name__ = spec.name
    return call
