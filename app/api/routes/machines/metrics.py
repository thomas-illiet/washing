"""Machine metric routes."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db
from app.api.routes.common import get_or_404, paginate_query
from internal.domain import normalize_application_code, normalize_dimension
from internal.contracts.http.resources import (
    MachineMetricAverageSortBy,
    MachineMetricAverageRead,
    MachineMetricFreshnessRead,
    MachineMetricFreshnessStatus,
    MachineMetricLatestRead,
    MachineMetricRead,
    MachineRead,
    PaginatedResponse,
    Scope,
    SortOrder,
)
from internal.infra.db.base import utcnow
from internal.infra.db.models import (
    Machine,
    MachineCPUMetric,
    MachineDiskMetric,
    MachineProvider,
    MachineProviderProvisioner,
    MachineRAMMetric,
)
from internal.usecases.metrics import calculate_machine_metric_average, calculate_machine_metric_averages


router = APIRouter(prefix="/machines", tags=["Machine Metrics"])

METRIC_MODELS = {
    "cpu": MachineCPUMetric,
    "ram": MachineRAMMetric,
    "disk": MachineDiskMetric,
}


def _filtered_machine_query(
    db: Session,
    *,
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
):
    """Build a machine query for metric aggregate endpoints."""
    query = db.query(Machine)
    normalized_application = normalize_application_code(application)
    normalized_environment = normalize_dimension(environment)
    normalized_region = normalize_dimension(region)
    if platform_id is not None:
        query = query.filter(Machine.platform_id == platform_id)
    if normalized_application is not None:
        query = query.filter(Machine.application == normalized_application)
    if normalized_environment is not None:
        query = query.filter(Machine.environment == normalized_environment)
    if normalized_region is not None:
        query = query.filter(Machine.region == normalized_region)
    return query


def _metric_query(
    scope: Scope,
    db: Session,
    platform_id: int | None = None,
    provider_id: int | None = None,
    provisioner_id: int | None = None,
    machine_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
):
    """Build the shared machine metric query for one scope."""
    model = METRIC_MODELS[scope]
    query = db.query(model).join(MachineProvider, model.provider_id == MachineProvider.id)

    if platform_id is not None:
        query = query.filter(MachineProvider.platform_id == platform_id)
    if provider_id is not None:
        query = query.filter(model.provider_id == provider_id)
    if provisioner_id is not None:
        query = query.join(MachineProviderProvisioner, MachineProviderProvisioner.provider_id == model.provider_id)
        query = query.filter(MachineProviderProvisioner.provisioner_id == provisioner_id)
    if machine_id is not None:
        query = query.filter(model.machine_id == machine_id)
    if start is not None:
        query = query.filter(model.date >= start)
    if end is not None:
        query = query.filter(model.date <= end)

    return model, query


@router.get("/metrics", response_model=PaginatedResponse[MachineMetricRead])
def list_machine_metrics(
    metric_type: Scope = Query(alias="type"),
    platform_id: int | None = None,
    provider_id: int | None = None,
    provisioner_id: int | None = None,
    machine_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    pagination: PaginationParams = Depends(PaginationParams),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MachineMetricRead]:
    """List paginated metrics for one metric type across machines."""
    model, query = _metric_query(metric_type, db, platform_id, provider_id, provisioner_id, machine_id, start, end)
    return paginate_query(query, MachineMetricRead, pagination, model.date.desc(), model.id.desc())


@router.get("/metrics/averages", response_model=PaginatedResponse[MachineMetricAverageRead])
def list_machine_metric_averages(
    metric_type: Scope = Query(default="cpu", alias="type"),
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    window_days: int = Query(default=30, ge=1, le=3650),
    as_of: date | None = None,
    threshold_percent: float = Query(default=5.0, ge=0, le=100),
    below_threshold_only: bool = False,
    sort_by: MachineMetricAverageSortBy = "hostname",
    sort_order: SortOrder = "asc",
    pagination: PaginationParams = Depends(PaginationParams),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MachineMetricAverageRead]:
    """List average utilization for filtered machines over a rolling window."""
    machines = (
        _filtered_machine_query(
            db,
            platform_id=platform_id,
            application=application,
            environment=environment,
            region=region,
        )
        .order_by(Machine.hostname.asc(), Machine.id.asc())
        .all()
    )
    averages = calculate_machine_metric_averages(
        db,
        machines,
        metric_type=metric_type,
        window_days=window_days,
        as_of=as_of,
        threshold_percent=threshold_percent,
    )
    if below_threshold_only:
        averages = [average for average in averages if average.below_threshold]

    reverse = sort_order == "desc"
    averages = sorted(averages, key=lambda average: _metric_average_sort_value(average, sort_by), reverse=reverse)
    paginated = averages[pagination.offset:pagination.offset + pagination.limit]
    return PaginatedResponse[MachineMetricAverageRead](
        items=[MachineMetricAverageRead.model_validate(average) for average in paginated],
        offset=pagination.offset,
        limit=pagination.limit,
        total=len(averages),
    )


@router.get("/metrics/freshness", response_model=PaginatedResponse[MachineMetricFreshnessRead])
def list_machine_metric_freshness(
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    stale_after_days: int = Query(default=7, ge=1, le=3650),
    as_of: date | None = None,
    stale_or_missing_only: bool = False,
    pagination: PaginationParams = Depends(PaginationParams),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MachineMetricFreshnessRead]:
    """List machines with latest metric dates and stale/missing status."""
    reference_date = as_of or utcnow().date()
    machines = (
        _filtered_machine_query(
            db,
            platform_id=platform_id,
            application=application,
            environment=environment,
            region=region,
        )
        .order_by(Machine.hostname.asc(), Machine.id.asc())
        .all()
    )
    freshness = [_metric_freshness(db, machine, stale_after_days, reference_date) for machine in machines]
    if stale_or_missing_only:
        freshness = [item for item in freshness if item.status != "fresh"]
    paginated = freshness[pagination.offset:pagination.offset + pagination.limit]
    return PaginatedResponse[MachineMetricFreshnessRead](
        items=paginated,
        offset=pagination.offset,
        limit=pagination.limit,
        total=len(freshness),
    )


@router.get("/{machine_id:int}/metrics", response_model=PaginatedResponse[MachineMetricRead])
def list_machine_metric_history(
    machine_id: int,
    metric_type: Scope = Query(alias="type"),
    provider_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    pagination: PaginationParams = Depends(PaginationParams),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MachineMetricRead]:
    """List paginated metrics for one machine and metric type."""
    get_or_404(db, Machine, machine_id, "machine not found")
    model, query = _metric_query(metric_type, db, provider_id=provider_id, machine_id=machine_id, start=start, end=end)
    return paginate_query(query, MachineMetricRead, pagination, model.date.desc(), model.id.desc())


@router.get("/{machine_id:int}/metrics/average", response_model=MachineMetricAverageRead)
def get_machine_metric_average(
    machine_id: int,
    metric_type: Scope = Query(default="cpu", alias="type"),
    window_days: int = Query(default=30, ge=1, le=3650),
    as_of: date | None = None,
    threshold_percent: float = Query(default=5.0, ge=0, le=100),
    db: Session = Depends(get_db),
) -> MachineMetricAverageRead:
    """Return average utilization for one machine metric scope over a rolling window."""
    machine = get_or_404(db, Machine, machine_id, "machine not found")
    average = calculate_machine_metric_average(
        db,
        machine,
        metric_type=metric_type,
        window_days=window_days,
        as_of=as_of,
        threshold_percent=threshold_percent,
    )
    return MachineMetricAverageRead.model_validate(average)


@router.get("/{machine_id:int}/metrics/latest", response_model=MachineMetricLatestRead)
def get_machine_latest_metrics(
    machine_id: int,
    db: Session = Depends(get_db),
) -> MachineMetricLatestRead:
    """Return the latest stored metric sample for each machine metric scope."""
    get_or_404(db, Machine, machine_id, "machine not found")
    latest = {}
    for scope, model in METRIC_MODELS.items():
        latest[scope] = (
            db.query(model)
            .filter(model.machine_id == machine_id)
            .order_by(model.date.desc(), model.id.desc())
            .first()
        )
    return MachineMetricLatestRead(**latest)


def _metric_average_sort_value(average, sort_by: MachineMetricAverageSortBy):
    """Return a stable Python sort key for metric average rows."""
    if sort_by == "hostname":
        return average.machine.hostname
    value = getattr(average, sort_by)
    return -1 if value is None else value


def _metric_freshness(
    db: Session,
    machine: Machine,
    stale_after_days: int,
    as_of: date,
) -> MachineMetricFreshnessRead:
    """Build freshness status for one machine."""
    cutoff = as_of - timedelta(days=stale_after_days)
    latest_dates: dict[Scope, date | None] = {}
    missing_scopes: list[Scope] = []
    stale_scopes: list[Scope] = []
    for scope, model in METRIC_MODELS.items():
        latest_date = (
            db.query(model.date)
            .filter(model.machine_id == machine.id)
            .order_by(model.date.desc(), model.id.desc())
            .limit(1)
            .scalar()
        )
        latest_dates[scope] = latest_date
        if latest_date is None:
            missing_scopes.append(scope)
        elif latest_date < cutoff:
            stale_scopes.append(scope)

    status: MachineMetricFreshnessStatus = "fresh"
    if missing_scopes:
        status = "missing"
    elif stale_scopes:
        status = "stale"
    return MachineMetricFreshnessRead(
        machine=MachineRead.model_validate(machine),
        latest_dates=latest_dates,
        missing_scopes=missing_scopes,
        stale_scopes=stale_scopes,
        stale_after_days=stale_after_days,
        as_of=as_of,
        status=status,
    )
