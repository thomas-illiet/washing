"""Machine capacity aggregation routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db
from internal.domain import normalize_application_code, normalize_dimension
from internal.contracts.http.resources import (
    MachineCapacityCostRead,
    MachineCapacityComparisonRead,
    MachineCapacityComparisonSegmentRead,
    MachineCapacityGroupBy,
    MachineCapacityGroupRead,
    MachineCapacityRatioRead,
    MachineCapacitySortBy,
    MachineCapacitySummaryRead,
    MachineCapacityTotalsRead,
    MachineRead,
    SortOrder,
)
from internal.infra.db.models import Machine, Platform


router = APIRouter(prefix="/machines", tags=["Machines"])
PRODUCTION_ENVIRONMENTS = ("PRD", "PROD")


def _capacity_query(
    db: Session,
    *,
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    min_cpu: float | None = None,
    max_cpu: float | None = None,
    min_ram_mb: float | None = None,
    max_ram_mb: float | None = None,
    min_disk_mb: float | None = None,
    max_disk_mb: float | None = None,
):
    """Build the shared machine query for capacity summaries."""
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
    if min_cpu is not None:
        query = query.filter(Machine.cpu >= min_cpu)
    if max_cpu is not None:
        query = query.filter(Machine.cpu <= max_cpu)
    if min_ram_mb is not None:
        query = query.filter(Machine.ram_mb >= min_ram_mb)
    if max_ram_mb is not None:
        query = query.filter(Machine.ram_mb <= max_ram_mb)
    if min_disk_mb is not None:
        query = query.filter(Machine.disk_mb >= min_disk_mb)
    if max_disk_mb is not None:
        query = query.filter(Machine.disk_mb <= max_disk_mb)
    return query


def _environment_capacity_query(
    db: Session,
    *,
    environment: str,
    platform_id: int | None = None,
    application: str | None = None,
    region: str | None = None,
):
    """Build a capacity query for one environment segment."""
    query = _capacity_query(
        db,
        platform_id=platform_id,
        application=application,
        region=region,
    )
    normalized_environment = _normalize_environment_segment(environment)
    if normalized_environment == "NON_PRD":
        query = query.filter(or_(Machine.environment.notin_(PRODUCTION_ENVIRONMENTS), Machine.environment.is_(None)))
    elif normalized_environment in PRODUCTION_ENVIRONMENTS:
        query = query.filter(Machine.environment.in_(PRODUCTION_ENVIRONMENTS))
    else:
        query = query.filter(Machine.environment == normalized_environment)
    return query


def _normalize_environment_segment(environment: str) -> str:
    """Normalize exact environments plus the non-production synthetic segment."""
    value = environment.strip().replace("-", "_").replace(" ", "_").upper()
    if value in {"NON_PRD", "NONPRD", "NOT_PRD", "NO_PRD", "NON_PROD", "NONPROD", "NOT_PROD", "NO_PROD"}:
        return "NON_PRD"
    if value in {"PRD", "PROD", "PRODUCTION"}:
        return "PRD"
    normalized = normalize_dimension(environment)
    return normalized or value


def _capacity_totals(query) -> MachineCapacityTotalsRead:
    """Aggregate capacity totals for a query."""
    machine_count, cpu_total, ram_mb_total, disk_mb_total = query.with_entities(
        func.count(Machine.id),
        func.sum(func.coalesce(Machine.cpu, 0.0)),
        func.sum(func.coalesce(Machine.ram_mb, 0.0)),
        func.sum(func.coalesce(Machine.disk_mb, 0.0)),
    ).one()
    ram_mb = float(ram_mb_total or 0.0)
    disk_mb = float(disk_mb_total or 0.0)
    return MachineCapacityTotalsRead(
        machine_count=int(machine_count or 0),
        cpu_total=float(cpu_total or 0.0),
        ram_mb_total=ram_mb,
        ram_gb_total=ram_mb / 1024,
        disk_mb_total=disk_mb,
        disk_gb_total=disk_mb / 1024,
    )


def _capacity_cost(query) -> MachineCapacityCostRead:
    """Estimate capacity cost with the resource prices configured on each platform."""
    cpu_cost, ram_cost, disk_cost = query.join(Platform, Machine.platform_id == Platform.id).with_entities(
        func.sum(func.coalesce(Machine.cpu, 0.0) * Platform.cpu_core_price),
        func.sum((func.coalesce(Machine.ram_mb, 0.0) / 1024.0) * Platform.ram_gb_price),
        func.sum((func.coalesce(Machine.disk_mb, 0.0) / 1024.0) * Platform.disk_gb_price),
    ).one()
    cpu = float(cpu_cost or 0.0)
    ram = float(ram_cost or 0.0)
    disk = float(disk_cost or 0.0)
    return MachineCapacityCostRead(
        cpu_cost=cpu,
        ram_cost=ram,
        disk_cost=disk,
        total_cost=cpu + ram + disk,
    )


def _ratio(numerator: float, denominator: float) -> float | None:
    """Return a rounded ratio, or None when the denominator is zero."""
    if denominator == 0:
        return None
    return round(numerator / denominator, 6)


def _capacity_ratio(
    numerator: MachineCapacityTotalsRead,
    denominator: MachineCapacityTotalsRead,
    numerator_cost: MachineCapacityCostRead | None = None,
    denominator_cost: MachineCapacityCostRead | None = None,
) -> MachineCapacityRatioRead:
    """Build capacity ratios between two total blocks."""
    return MachineCapacityRatioRead(
        machine_count_ratio=_ratio(float(numerator.machine_count), float(denominator.machine_count)),
        cpu_ratio=_ratio(numerator.cpu_total, denominator.cpu_total),
        ram_ratio=_ratio(numerator.ram_mb_total, denominator.ram_mb_total),
        disk_ratio=_ratio(numerator.disk_mb_total, denominator.disk_mb_total),
        cost_ratio=(
            _ratio(numerator_cost.total_cost, denominator_cost.total_cost)
            if numerator_cost is not None and denominator_cost is not None
            else None
        ),
    )


def _group_capacity(query, group_by: MachineCapacityGroupBy, include_costs: bool) -> list[MachineCapacityGroupRead]:
    """Aggregate capacity by one machine dimension."""
    group_column = {
        "application": Machine.application,
        "environment": Machine.environment,
        "region": Machine.region,
        "platform": Machine.platform_id,
    }[group_by]
    grouped_rows = (
        query.with_entities(
            group_column,
            func.count(Machine.id),
            func.sum(func.coalesce(Machine.cpu, 0.0)),
            func.sum(func.coalesce(Machine.ram_mb, 0.0)),
            func.sum(func.coalesce(Machine.disk_mb, 0.0)),
        )
        .group_by(group_column)
        .order_by(group_column.asc())
        .all()
    )
    cost_by_key = _group_costs(query, group_column) if include_costs else {}
    groups = []
    for key, machine_count, cpu_total, ram_mb_total, disk_mb_total in grouped_rows:
        ram_mb = float(ram_mb_total or 0.0)
        disk_mb = float(disk_mb_total or 0.0)
        key_text = "UNKNOWN" if key is None else str(key)
        groups.append(
            MachineCapacityGroupRead(
                group_by=group_by,
                key=key_text,
                totals=MachineCapacityTotalsRead(
                    machine_count=int(machine_count or 0),
                    cpu_total=float(cpu_total or 0.0),
                    ram_mb_total=ram_mb,
                    ram_gb_total=ram_mb / 1024,
                    disk_mb_total=disk_mb,
                    disk_gb_total=disk_mb / 1024,
                ),
                estimated_cost=cost_by_key.get(key_text),
            )
        )
    return groups


def _group_costs(query, group_column) -> dict[str, MachineCapacityCostRead]:
    """Estimate capacity cost per group key."""
    rows = (
        query.join(Platform, Machine.platform_id == Platform.id)
        .with_entities(
            group_column,
            func.sum(func.coalesce(Machine.cpu, 0.0) * Platform.cpu_core_price),
            func.sum((func.coalesce(Machine.ram_mb, 0.0) / 1024.0) * Platform.ram_gb_price),
            func.sum((func.coalesce(Machine.disk_mb, 0.0) / 1024.0) * Platform.disk_gb_price),
        )
        .group_by(group_column)
        .all()
    )
    costs = {}
    for key, cpu_cost, ram_cost, disk_cost in rows:
        cpu = float(cpu_cost or 0.0)
        ram = float(ram_cost or 0.0)
        disk = float(disk_cost or 0.0)
        costs["UNKNOWN" if key is None else str(key)] = MachineCapacityCostRead(
            cpu_cost=cpu,
            ram_cost=ram,
            disk_cost=disk,
            total_cost=cpu + ram + disk,
        )
    return costs


def _sort_expression(sort_by: MachineCapacitySortBy, sort_order: SortOrder):
    """Return the SQLAlchemy sort expression for a capacity summary."""
    column = {
        "hostname": Machine.hostname,
        "application": Machine.application,
        "environment": Machine.environment,
        "region": Machine.region,
        "cpu": Machine.cpu,
        "ram_mb": Machine.ram_mb,
        "disk_mb": Machine.disk_mb,
    }[sort_by]
    return column.desc() if sort_order == "desc" else column.asc()


@router.get("/capacity/summary", response_model=MachineCapacitySummaryRead)
def get_machine_capacity_summary(
    platform_id: int | None = None,
    application: str | None = None,
    environment: str | None = None,
    region: str | None = None,
    min_cpu: float | None = Query(default=None, ge=0),
    max_cpu: float | None = Query(default=None, ge=0),
    min_ram_mb: float | None = Query(default=None, ge=0),
    max_ram_mb: float | None = Query(default=None, ge=0),
    min_disk_mb: float | None = Query(default=None, ge=0),
    max_disk_mb: float | None = Query(default=None, ge=0),
    group_by: MachineCapacityGroupBy | None = None,
    include_costs: bool = False,
    sort_by: MachineCapacitySortBy = "hostname",
    sort_order: SortOrder = "asc",
    pagination: PaginationParams = Depends(PaginationParams),
    db: Session = Depends(get_db),
) -> MachineCapacitySummaryRead:
    """Return capacity totals, optional cost estimates, groups, and matching machines."""
    query = _capacity_query(
        db,
        platform_id=platform_id,
        application=application,
        environment=environment,
        region=region,
        min_cpu=min_cpu,
        max_cpu=max_cpu,
        min_ram_mb=min_ram_mb,
        max_ram_mb=max_ram_mb,
        min_disk_mb=min_disk_mb,
        max_disk_mb=max_disk_mb,
    )
    total = query.count()
    items = (
        query.order_by(_sort_expression(sort_by, sort_order), Machine.id.asc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return MachineCapacitySummaryRead(
        items=[MachineRead.model_validate(machine) for machine in items],
        offset=pagination.offset,
        limit=pagination.limit,
        total=total,
        totals=_capacity_totals(query),
        estimated_cost=_capacity_cost(query) if include_costs else None,
        groups=_group_capacity(query, group_by, include_costs) if group_by is not None else [],
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/capacity/environment-comparison", response_model=MachineCapacityComparisonRead)
def get_machine_capacity_environment_comparison(
    baseline_environment: str = "PRD",
    comparison_environment: str = "NON_PRD",
    platform_id: int | None = None,
    application: str | None = None,
    region: str | None = None,
    include_costs: bool = False,
    db: Session = Depends(get_db),
) -> MachineCapacityComparisonRead:
    """Compare capacity totals and ratios between two environment segments."""
    baseline_key = _normalize_environment_segment(baseline_environment)
    comparison_key = _normalize_environment_segment(comparison_environment)
    baseline_query = _environment_capacity_query(
        db,
        environment=baseline_key,
        platform_id=platform_id,
        application=application,
        region=region,
    )
    comparison_query = _environment_capacity_query(
        db,
        environment=comparison_key,
        platform_id=platform_id,
        application=application,
        region=region,
    )
    baseline_totals = _capacity_totals(baseline_query)
    comparison_totals = _capacity_totals(comparison_query)
    baseline_cost = _capacity_cost(baseline_query) if include_costs else None
    comparison_cost = _capacity_cost(comparison_query) if include_costs else None
    baseline = MachineCapacityComparisonSegmentRead(
        label=baseline_key,
        environment=baseline_key,
        totals=baseline_totals,
        estimated_cost=baseline_cost,
    )
    comparison = MachineCapacityComparisonSegmentRead(
        label=comparison_key,
        environment=comparison_key,
        totals=comparison_totals,
        estimated_cost=comparison_cost,
    )
    return MachineCapacityComparisonRead(
        baseline=baseline,
        comparison=comparison,
        baseline_to_comparison_ratio=_capacity_ratio(
            baseline_totals,
            comparison_totals,
            baseline_cost,
            comparison_cost,
        ),
        comparison_to_baseline_ratio=_capacity_ratio(
            comparison_totals,
            baseline_totals,
            comparison_cost,
            baseline_cost,
        ),
    )
