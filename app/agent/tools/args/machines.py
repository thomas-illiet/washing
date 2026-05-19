"""Machine LangChain tool argument schemas."""

from datetime import date
from typing import Literal

from pydantic import Field

from app.agent.tools.args.common import PaginationArgs, ToolArgs


MetricScope = Literal["cpu", "ram", "disk"]
OptimizationStatus = Literal["ready", "partial", "error"]
OptimizationAction = Literal["scale_up", "scale_down", "mixed", "keep", "insufficient_data", "unavailable"]


class MachineListArgs(PaginationArgs):
    """Arguments for machine_list."""

    application_id: int | None = Field(default=None, gt=0, description="Optional application id.")
    application_name: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class MachineSearchArgs(PaginationArgs):
    """Arguments for machine_search."""

    query: str | None = Field(default=None, description="Optional free-text search term.")
    hostname: str | None = Field(default=None, description="Optional machine hostname.")
    external_id: str | None = Field(default=None, description="Optional provider-specific external id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class MachineGetArgs(ToolArgs):
    """Arguments for machine detail tools."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


class MachineFindByNameArgs(PaginationArgs):
    """Arguments for machine_find_by_name."""

    query: str = Field(description="Machine hostname or visible name.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class MachineFindByExternalIdArgs(PaginationArgs):
    """Arguments for machine_find_by_external_id."""

    external_id: str = Field(description="Provider-specific machine external id.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class MachineIdentityResolveArgs(ToolArgs):
    """Arguments for machine_identity_resolve."""

    query: str = Field(description="Hostname, external id, or free-text machine search term.")
    hostname: str | None = Field(default=None, description="Optional hostname override.")
    external_id: str | None = Field(default=None, description="Optional external id override.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    page_size: int = Field(default=25, ge=1, le=200, description="Number of candidates per search.")


class MachineFlavorHistoryListArgs(PaginationArgs):
    """Arguments for machine_flavor_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")


class MachineFlavorTimelineArgs(MachineGetArgs):
    """Arguments for machine_flavor_timeline_get."""

    page_size: int = Field(default=200, ge=1, le=200, description="Number of flavor events to include.")


class MachineMetricsListArgs(PaginationArgs):
    """Arguments for machine_metrics_list."""

    metric_type: MetricScope = Field(description="Machine metric scope.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    machine_id: int | None = Field(default=None, gt=0, description="Optional machine id.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


class MachineMetricHistoryListArgs(PaginationArgs):
    """Arguments for machine_metric_history_list."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    metric_type: MetricScope = Field(description="Machine metric scope.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


class MachineScopedMetricHistoryArgs(PaginationArgs):
    """Arguments for machine CPU/RAM/disk metric history tools."""

    machine_id: int = Field(gt=0, description="Machine id returned by machine_list or machine_search.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")


class MachineScopedMetricSummaryArgs(MachineGetArgs):
    """Arguments for machine CPU/RAM/disk metric summary tools."""

    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")
    sample_limit: int = Field(default=200, ge=1, le=200, description="Maximum number of samples to summarize.")


class MachineMetricAndFlavorTimelineArgs(MachineGetArgs):
    """Arguments for machine_metric_and_flavor_timeline_get."""

    metric_type: MetricScope | None = Field(default=None, description="Optional metric scope.")
    start: date | None = Field(default=None, description="Optional inclusive start date.")
    end: date | None = Field(default=None, description="Optional inclusive end date.")
    page_size: int = Field(default=50, ge=1, le=200, description="Number of records per metric/flavor query.")


class MachineOptimizationsListArgs(PaginationArgs):
    """Arguments for machine_optimizations_list."""

    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")
    machine_id: int | None = Field(default=None, gt=0, description="Optional machine id.")
    application: str | None = Field(default=None, description="Optional application code.")
    environment: str | None = Field(default=None, description="Optional environment filter.")
    region: str | None = Field(default=None, description="Optional region filter.")
    status: OptimizationStatus | None = Field(default=None, description="Optional optimization status filter.")
    action: OptimizationAction | None = Field(default=None, description="Optional optimization action filter.")
