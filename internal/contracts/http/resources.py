"""HTTP request and response schemas."""

from datetime import date, datetime
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from internal.domain.cron import validate_cron_expression
from internal.infra.security import sanitize_operational_error, sanitize_task_result


Scope = Literal["cpu", "ram", "disk"]
MachineCapacityGroupBy = Literal["application", "environment", "region", "platform"]
MachineCapacitySortBy = Literal["hostname", "application", "environment", "region", "cpu", "ram_mb", "disk_mb"]
SortOrder = Literal["asc", "desc"]
MachineMetricAverageSortBy = Literal[
    "hostname",
    "average_usage_percent",
    "minimum_usage_percent",
    "peak_usage_percent",
    "sample_count",
]
MachineMetricFreshnessStatus = Literal["fresh", "stale", "missing"]
TaskExecutionStatus = Literal["PENDING", "STARTED", "SUCCESS", "FAILURE", "RETRY", "REVOKED"]
ApplicationSyncType = Literal["inventory_discovery", "metrics"]
MachineOptimizationStatus = Literal["ready", "partial", "error"]
MachineOptimizationAction = Literal["scale_up", "scale_down", "mixed", "keep", "insufficient_data", "unavailable"]
ApplicationStatsWindowDays = Literal[7, 15, 30]
ApplicationOptimizationConfidence = Literal["high", "medium", "low", "none"]
MachineOptimizationScopeStatus = Literal[
    "ok",
    "missing_provider",
    "ambiguous_provider",
    "insufficient_data",
    "missing_current_capacity",
]
MachineOptimizationScopeAction = Literal["scale_up", "scale_down", "keep", "insufficient_data", "unavailable"]
MachineMetricAverageStatus = Literal["ok", "insufficient_data"]
ResourceT = TypeVar("ResourceT")
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# Shared schema building blocks.
class ApiModel(BaseModel):
    """Base Pydantic model configured for ORM serialization."""
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class CronModel(ApiModel):
    """Base schema that validates cron expressions when present."""
    @field_validator("cron", check_fields=False)
    @classmethod
    def validate_cron(cls, value: str | None) -> str | None:
        """Validate a cron expression through the shared domain helper."""
        if value is not None:
            return validate_cron_expression(value)
        return value


# Product metadata resources.
class ProductVersionRead(ApiModel):
    """Product build metadata exposed by the utilities API."""
    commit_id: str
    build_date: datetime
    version_number: str


# Platform and application resources.
class PlatformCreate(ApiModel):
    """Payload used to create a platform."""
    name: NonEmptyStr
    description: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class PlatformUpdate(ApiModel):
    """Patch payload for a platform."""
    description: str | None = None
    extra: dict[str, Any] | None = None


class PlatformRead(PlatformCreate):
    """Public representation of a platform."""
    id: int
    created_at: datetime
    updated_at: datetime


class PlatformResourcePricesRead(ApiModel):
    """Configured unit prices for one platform."""
    platform_id: int
    cpu_core_price: float = Field(ge=0)
    ram_gb_price: float = Field(ge=0)
    disk_gb_price: float = Field(ge=0)


class PlatformResourcePricesUpdate(ApiModel):
    """Patch payload for one platform's resource prices."""
    cpu_core_price: float | None = Field(default=None, ge=0)
    ram_gb_price: float | None = Field(default=None, ge=0)
    disk_gb_price: float | None = Field(default=None, ge=0)


class PlatformSummaryRead(ApiModel):
    """Aggregated operational summary for one platform."""
    platform_id: int
    machines: int
    applications: int
    providers: int
    enabled_providers: int
    provisioners: int
    enabled_provisioners: int
    current_optimizations: int
    current_optimizations_by_status: dict[MachineOptimizationStatus, int] = Field(default_factory=dict)
    current_optimizations_by_action: dict[MachineOptimizationAction, int] = Field(default_factory=dict)


class ApplicationRead(ApiModel):
    """Public representation of an application."""
    id: int
    name: NonEmptyStr
    environment: NonEmptyStr
    region: NonEmptyStr
    sync_at: datetime | None = None
    sync_scheduled_at: datetime | None = None
    sync_error: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("sync_error", mode="before")
    @classmethod
    def sanitize_sync_error(cls, value: str | None) -> str | None:
        """Keep exposed sync errors inside the bounded safe vocabulary."""
        return sanitize_operational_error(value)


# Provisioner resources.
class ProvisionerRead(CronModel):
    """Generic provisioner view without typed config fields."""
    id: int
    platform_id: int
    name: str
    type: str
    enabled: bool
    cron: str
    last_scheduled_at: datetime | None = None
    last_run_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("last_error", mode="before")
    @classmethod
    def sanitize_last_error(cls, value: str | None) -> str | None:
        """Keep exposed provisioner errors inside the bounded safe vocabulary."""
        return sanitize_operational_error(value)


class CapsuleProvisionerCreate(CronModel):
    """Create payload for a Capsule provisioner."""
    platform_id: int
    name: NonEmptyStr
    cron: str = "*/5 * * * *"
    token: NonEmptyStr
    parameters: dict[str, str] = Field(default_factory=dict)


class CapsuleProvisionerUpdate(CronModel):
    """Patch payload for a Capsule provisioner."""
    platform_id: int | None = None
    name: NonEmptyStr | None = None
    cron: str | None = None
    token: NonEmptyStr | None = None
    parameters: dict[str, str] | None = None


class CapsuleProvisionerRead(ProvisionerRead):
    """Capsule provisioner view exposing editable non-secret config."""
    has_token: bool
    parameters: dict[str, str] = Field(default_factory=dict)


class DynatraceProvisionerCreate(CapsuleProvisionerCreate):
    """Create payload for a Dynatrace provisioner."""
    url: AnyHttpUrl


class DynatraceProvisionerUpdate(CapsuleProvisionerUpdate):
    """Patch payload for a Dynatrace provisioner."""
    url: AnyHttpUrl | None = None


class DynatraceProvisionerRead(ProvisionerRead):
    """Dynatrace provisioner view with visible URL and hidden token."""
    url: str
    has_token: bool


class MockProvisionerCreate(CronModel):
    """Create payload for a development-only mock provisioner."""
    platform_id: int
    name: NonEmptyStr
    cron: str = "*/5 * * * *"
    preset: NonEmptyStr = "single-vm"


class MockProvisionerUpdate(CronModel):
    """Patch payload for a development-only mock provisioner."""
    platform_id: int | None = None
    name: NonEmptyStr | None = None
    cron: str | None = None
    preset: NonEmptyStr | None = None


class MockProvisionerRead(ProvisionerRead):
    """Mock provisioner view exposing the selected fake-data preset."""
    preset: str


# Provider resources.
class ProviderRead(ApiModel):
    """Generic provider view without exposing raw config storage."""
    id: int
    platform_id: int
    name: str
    type: str
    scope: Scope
    enabled: bool
    provisioner_ids: list[int]
    last_run_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("last_error", mode="before")
    @classmethod
    def sanitize_last_error(cls, value: str | None) -> str | None:
        """Keep exposed provider errors inside the bounded safe vocabulary."""
        return sanitize_operational_error(value)


class PrometheusProviderCreate(ApiModel):
    """Create payload for a Prometheus provider."""
    platform_id: int
    name: NonEmptyStr
    scope: Scope
    url: AnyHttpUrl
    query: NonEmptyStr


class PrometheusProviderUpdate(ApiModel):
    """Patch payload for a Prometheus provider."""
    platform_id: int | None = None
    name: NonEmptyStr | None = None
    scope: Scope | None = None
    url: AnyHttpUrl | None = None
    query: NonEmptyStr | None = None


class PrometheusProviderRead(ProviderRead):
    """Prometheus provider view with typed query configuration."""
    url: str
    query: str


class DynatraceProviderCreate(ApiModel):
    """Create payload for a Dynatrace provider."""
    platform_id: int
    name: NonEmptyStr
    scope: Scope
    url: AnyHttpUrl
    token: NonEmptyStr
    provisioner_ids: list[int] = Field(default_factory=list)


class DynatraceProviderUpdate(ApiModel):
    """Patch payload for a Dynatrace provider."""
    platform_id: int | None = None
    name: NonEmptyStr | None = None
    scope: Scope | None = None
    url: AnyHttpUrl | None = None
    token: NonEmptyStr | None = None


class DynatraceProviderRead(ProviderRead):
    """Dynatrace provider view with visible URL and hidden token."""
    url: str
    has_token: bool


class MockProviderCreate(ApiModel):
    """Create payload for a development-only mock metric provider."""
    platform_id: int
    name: NonEmptyStr
    scope: Scope


class MockProviderUpdate(ApiModel):
    """Patch payload for a development-only mock metric provider."""
    platform_id: int | None = None
    name: NonEmptyStr | None = None
    scope: Scope | None = None


class MockProviderRead(ApiModel):
    """Mock provider view exposing only shared random-provider metadata."""
    id: int
    platform_id: int
    name: str
    type: str
    scope: Scope
    enabled: bool
    last_run_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("last_error", mode="before")
    @classmethod
    def sanitize_last_error(cls, value: str | None) -> str | None:
        """Keep exposed provider errors inside the bounded safe vocabulary."""
        return sanitize_operational_error(value)


# Machine and metric resources.
class MachineCreate(ApiModel):
    """Payload used to create a machine."""
    platform_id: int
    application: NonEmptyStr | None = None
    source_provisioner_id: int | None = None
    external_id: str | None = None
    hostname: NonEmptyStr
    region: NonEmptyStr | None = None
    environment: NonEmptyStr | None = None
    cpu: float | None = None
    ram_mb: float | None = None
    disk_mb: float | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class MachineUpdate(ApiModel):
    """Patch payload for a machine."""
    platform_id: int | None = None
    application: NonEmptyStr | None = None
    source_provisioner_id: int | None = None
    external_id: str | None = None
    hostname: NonEmptyStr | None = None
    region: NonEmptyStr | None = None
    environment: NonEmptyStr | None = None
    cpu: float | None = None
    ram_mb: float | None = None
    disk_mb: float | None = None
    extra: dict[str, Any] | None = None


class MachineRead(MachineCreate):
    """Public representation of a machine."""
    id: int
    created_at: datetime
    updated_at: datetime


class MachineCapacityTotalsRead(ApiModel):
    """Aggregated allocated capacity for a machine collection."""
    machine_count: int
    cpu_total: float
    ram_mb_total: float
    ram_gb_total: float
    disk_mb_total: float
    disk_gb_total: float


class MachineCapacityCostRead(ApiModel):
    """Estimated capacity cost for a machine collection."""
    cpu_cost: float
    ram_cost: float
    disk_cost: float
    total_cost: float


class MachineCapacityGroupRead(ApiModel):
    """Capacity totals for one group in a machine collection."""
    group_by: MachineCapacityGroupBy
    key: str
    totals: MachineCapacityTotalsRead
    estimated_cost: MachineCapacityCostRead | None = None


class MachineCapacityRatioRead(ApiModel):
    """Capacity ratios between two machine capacity segments."""
    machine_count_ratio: float | None = None
    cpu_ratio: float | None = None
    ram_ratio: float | None = None
    disk_ratio: float | None = None
    cost_ratio: float | None = None


class MachineCapacityComparisonSegmentRead(ApiModel):
    """One side of a capacity comparison."""
    label: str
    environment: str
    totals: MachineCapacityTotalsRead
    estimated_cost: MachineCapacityCostRead | None = None


class MachineCapacityComparisonRead(ApiModel):
    """Capacity comparison between two environment segments."""
    baseline: MachineCapacityComparisonSegmentRead
    comparison: MachineCapacityComparisonSegmentRead
    baseline_to_comparison_ratio: MachineCapacityRatioRead
    comparison_to_baseline_ratio: MachineCapacityRatioRead


class MachineCapacitySummaryRead(ApiModel):
    """Capacity totals, optional costs, groups, and matching machine rows."""
    items: list[MachineRead]
    offset: int
    limit: int
    total: int
    totals: MachineCapacityTotalsRead
    estimated_cost: MachineCapacityCostRead | None = None
    groups: list[MachineCapacityGroupRead] = Field(default_factory=list)
    sort_by: MachineCapacitySortBy
    sort_order: SortOrder


class MachineFlavorHistoryRead(ApiModel):
    """Public representation of one machine flavor change."""
    id: int
    machine_id: int
    source_provisioner_id: int | None = None
    cpu: float | None = None
    ram_mb: float | None = None
    disk_mb: float | None = None
    changed_at: datetime


class MachineMetricRead(ApiModel):
    """Public representation of one stored machine metric sample."""
    id: int
    provider_id: int
    machine_id: int
    date: date
    value: int


class MachineMetricLatestRead(ApiModel):
    """Latest stored metric sample for each machine metric scope."""
    cpu: MachineMetricRead | None = None
    ram: MachineMetricRead | None = None
    disk: MachineMetricRead | None = None


class MachineMetricAverageRead(ApiModel):
    """Average utilization for one machine metric scope over a date window."""
    machine: MachineRead
    metric_type: Scope
    unit: Literal["percent"] = "percent"
    start_date: date
    end_date: date
    sample_count: int
    average_usage_percent: float | None = None
    minimum_usage_percent: float | None = None
    peak_usage_percent: float | None = None
    threshold_percent: float
    below_threshold: bool
    status: MachineMetricAverageStatus


class MachineMetricFreshnessRead(ApiModel):
    """Freshness status for the latest metrics of one machine."""
    machine: MachineRead
    latest_dates: dict[Scope, date | None]
    missing_scopes: list[Scope]
    stale_scopes: list[Scope]
    stale_after_days: int
    as_of: date
    status: MachineMetricFreshnessStatus


class MachineOptimizationResourceRead(ApiModel):
    """Public resource recommendation inside a stored optimization."""
    status: MachineOptimizationScopeStatus
    action: MachineOptimizationScopeAction
    current: float | None = None
    recommended: float | None = None
    unit: Literal["cores", "mb"]
    utilization_percent: float | None = None
    reason: str


class MachineOptimizationRead(ApiModel):
    """Public representation of one machine optimization."""
    id: int
    machine_id: int
    status: MachineOptimizationStatus
    action: MachineOptimizationAction
    computed_at: datetime
    resources: dict[Scope, MachineOptimizationResourceRead]
    created_at: datetime
    updated_at: datetime


# Chat-first read-only application resources.
class ApplicationDimensionListRead(ApiModel):
    """Distinct application dimension values."""
    items: list[str]
    total: int


class ApplicationResourceStatsRead(ApiModel):
    """Allocated capacity and observed utilization for one resource scope."""
    allocated: float
    allocated_unit: Literal["cores", "mb"]
    average_usage_percent: float | None = None
    peak_usage_percent: float | None = None
    sample_count: int


class ApplicationStatsRead(ApiModel):
    """Application capacity and utilization stats over a supported rolling window."""
    application: ApplicationRead
    window_days: ApplicationStatsWindowDays
    start_date: date | None = None
    end_date: date | None = None
    machine_count: int
    resources: dict[Scope, ApplicationResourceStatsRead]


class ApplicationOptimizationResourceSummaryRead(ApiModel):
    """Aggregated optimization sizing for one resource scope."""
    unit: Literal["cores", "mb"]
    current_total: float | None = None
    recommended_total: float | None = None
    delta: float | None = None
    reclaimable_capacity: float
    additional_capacity: float
    recommendations_by_status: dict[MachineOptimizationScopeStatus, int] = Field(default_factory=dict)
    recommendations_by_action: dict[MachineOptimizationScopeAction, int] = Field(default_factory=dict)
    average_utilization_percent: float | None = None
    reasons: list[str] = Field(default_factory=list)


class ApplicationOptimizationSummaryRead(ApiModel):
    """Aggregated current optimization recommendations for one application."""
    application: ApplicationRead
    machine_count: int
    optimization_count: int
    recommendations_by_status: dict[MachineOptimizationStatus, int] = Field(default_factory=dict)
    recommendations_by_action: dict[MachineOptimizationAction, int] = Field(default_factory=dict)
    resources: dict[Scope, ApplicationOptimizationResourceSummaryRead]
    confidence: ApplicationOptimizationConfidence
    confidence_score: float
    justification: str


class MachineDetailRead(ApiModel):
    """Machine detail used by chat-first agent responses."""
    machine: MachineRead
    latest_metrics: MachineMetricLatestRead
    current_optimization: MachineOptimizationRead | None = None


# Shared envelopes and async task resources.
class PaginatedResponse(ApiModel, Generic[ResourceT]):
    """Simple offset/limit paginated response payload."""
    items: list[ResourceT]
    offset: int
    limit: int
    total: int


class TaskEnqueueResponse(ApiModel):
    """Response returned when a Celery task has been enqueued."""
    task_id: str


class TaskExecutionRead(ApiModel):
    """Public representation of one tracked Celery task execution."""
    task_id: str
    task_name: str
    status: TaskExecutionStatus
    resource_type: str | None = None
    resource_id: int | None = None
    queued_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    result: dict[str, Any] | None = None
    error: str | None = None

    @field_validator("result", mode="before")
    @classmethod
    def sanitize_result(cls, value: object) -> dict[str, Any] | None:
        """Expose only the safe subset of stored task result keys."""
        return sanitize_task_result(value)

    @field_validator("error", mode="before")
    @classmethod
    def sanitize_error(cls, value: str | None) -> str | None:
        """Keep exposed task errors inside the bounded safe vocabulary."""
        return sanitize_operational_error(value)
