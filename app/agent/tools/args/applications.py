"""Application LangChain tool argument schemas."""

from typing import Literal

from pydantic import Field

from app.agent.tools.args.common import PaginationArgs, ToolArgs


StatsWindowDays = Literal[7, 15, 30]


class ApplicationListArgs(PaginationArgs):
    """Arguments for application_list."""

    environment: str | None = Field(default=None, description="Optional application environment.")
    region: str | None = Field(default=None, description="Optional application region.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class ApplicationSearchArgs(ApplicationListArgs):
    """Arguments for application_search."""

    query: str = Field(description="Free-text application search term.")


class ApplicationGetArgs(ToolArgs):
    """Arguments for application detail tools."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


class ApplicationRegionsArgs(ToolArgs):
    """Arguments for application_regions_list."""

    environment: str | None = Field(default=None, description="Optional environment filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class ApplicationEnvironmentsArgs(ToolArgs):
    """Arguments for application_environments_list."""

    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class ApplicationMachinesListArgs(PaginationArgs):
    """Arguments for application_machines_list."""

    application_id: int = Field(gt=0, description="Application id returned by application_list or application_search.")


class ApplicationMachinesByNameListArgs(PaginationArgs):
    """Arguments for application_machines_by_name_list."""

    name: str = Field(description="Application code.")
    environment: str | None = Field(default=None, description="Optional environment filter. Omit to include all environments.")
    region: str | None = Field(default=None, description="Optional region filter.")
    platform_id: int | None = Field(default=None, gt=0, description="Optional platform id.")


class ApplicationStatsArgs(ApplicationGetArgs):
    """Arguments for application_stats_get."""

    window_days: StatsWindowDays = Field(default=7, description="Rolling stats window in days.")


class ApplicationOptimizationsListArgs(ApplicationMachinesListArgs):
    """Arguments for application_optimizations_list."""


class ApplicationOptimizationSummaryArgs(ApplicationGetArgs):
    """Arguments for application_optimization_summary_get."""


class ApplicationCapacityReviewArgs(ApplicationGetArgs):
    """Arguments for application_capacity_review_get."""

    window_days: StatsWindowDays = Field(default=7, description="Rolling stats window in days.")
    machine_page_size: int = Field(default=25, ge=1, le=200, description="Number of machines to include.")


class ApplicationReclaimableCapacityArgs(ApplicationGetArgs):
    """Arguments for application_reclaimable_capacity_get."""
