"""Provider metric collection and read aggregation use cases."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from sqlalchemy import func
from sqlalchemy.orm import Query, Session, selectinload

from internal.domain import normalize_external_id, normalize_hostname
from internal.infra.connectors.base import MetricRecord
from internal.infra.connectors.registry import get_metric_collector
from internal.infra.db.base import utcnow
from internal.infra.db.models import Machine, MachineCPUMetric, MachineDiskMetric, MachineProvider, MachineRAMMetric
from internal.infra.security import sanitize_operational_error
from internal.usecases.optimizations import refresh_machine_optimization


METRIC_MODELS = {
    "cpu": MachineCPUMetric,
    "ram": MachineRAMMetric,
    "disk": MachineDiskMetric,
}
MetricScope = Literal["cpu", "ram", "disk"]
MetricAverageStatus = Literal["ok", "insufficient_data"]


@dataclass(frozen=True)
class MetricAverageWindow:
    """Inclusive date window used to aggregate daily metric samples."""

    start_date: date
    end_date: date


@dataclass(frozen=True)
class MachineMetricAverage:
    """Average utilization for one machine over one metric scope."""

    machine: Machine
    metric_type: MetricScope
    start_date: date
    end_date: date
    sample_count: int
    average_usage_percent: float | None
    minimum_usage_percent: float | None
    peak_usage_percent: float | None
    threshold_percent: float
    below_threshold: bool
    status: MetricAverageStatus


def metric_model_for_code(code: str):
    """Return the SQLAlchemy metric table for a metric type code."""
    try:
        return METRIC_MODELS[code.lower()]
    except KeyError as exc:
        raise ValueError(f"unsupported metric type table for code: {code}") from exc


def metric_average_window(window_days: int = 30, as_of: date | None = None) -> MetricAverageWindow:
    """Return the inclusive date window for a rolling metric average."""
    if window_days < 1:
        raise ValueError("window_days must be greater than or equal to 1")
    end_date = as_of or utcnow().date()
    return MetricAverageWindow(
        start_date=end_date - timedelta(days=window_days - 1),
        end_date=end_date,
    )


def calculate_machine_metric_average(
    db: Session,
    machine: Machine,
    *,
    metric_type: MetricScope = "cpu",
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
) -> MachineMetricAverage:
    """Calculate one machine's average metric utilization for a rolling window."""
    return calculate_machine_metric_averages(
        db,
        [machine],
        metric_type=metric_type,
        window_days=window_days,
        as_of=as_of,
        threshold_percent=threshold_percent,
    )[0]


def calculate_machine_metric_averages(
    db: Session,
    machines: list[Machine],
    *,
    metric_type: MetricScope = "cpu",
    window_days: int = 30,
    as_of: date | None = None,
    threshold_percent: float = 5.0,
) -> list[MachineMetricAverage]:
    """Calculate average metric utilization for multiple machines in one query."""
    metric_model = metric_model_for_code(metric_type)
    window = metric_average_window(window_days, as_of)
    machine_ids = [machine.id for machine in machines]
    if not machine_ids:
        return []

    aggregate_rows = (
        db.query(
            metric_model.machine_id,
            func.avg(metric_model.value),
            func.min(metric_model.value),
            func.max(metric_model.value),
            func.count(metric_model.id),
        )
        .filter(metric_model.machine_id.in_(machine_ids))
        .filter(metric_model.date >= window.start_date)
        .filter(metric_model.date <= window.end_date)
        .group_by(metric_model.machine_id)
        .all()
    )
    aggregates_by_machine_id = {
        int(machine_id): {
            "average": float(average) if average is not None else None,
            "minimum": float(minimum) if minimum is not None else None,
            "peak": float(peak) if peak is not None else None,
            "sample_count": int(sample_count or 0),
        }
        for machine_id, average, minimum, peak, sample_count in aggregate_rows
    }
    return [
        _build_machine_metric_average(
            machine,
            metric_type=metric_type,
            window=window,
            threshold_percent=threshold_percent,
            aggregate=aggregates_by_machine_id.get(machine.id),
        )
        for machine in machines
    ]


def _build_machine_metric_average(
    machine: Machine,
    *,
    metric_type: MetricScope,
    window: MetricAverageWindow,
    threshold_percent: float,
    aggregate: dict[str, float | int | None] | None,
) -> MachineMetricAverage:
    """Build the read model for one machine aggregate row."""
    sample_count = int(aggregate["sample_count"]) if aggregate is not None else 0
    average = float(aggregate["average"]) if aggregate is not None and aggregate["average"] is not None else None
    below_threshold = sample_count > 0 and average is not None and average <= threshold_percent
    return MachineMetricAverage(
        machine=machine,
        metric_type=metric_type,
        start_date=window.start_date,
        end_date=window.end_date,
        sample_count=sample_count,
        average_usage_percent=average,
        minimum_usage_percent=(
            float(aggregate["minimum"]) if aggregate is not None and aggregate["minimum"] is not None else None
        ),
        peak_usage_percent=float(aggregate["peak"]) if aggregate is not None and aggregate["peak"] is not None else None,
        threshold_percent=float(threshold_percent),
        below_threshold=below_threshold,
        status="ok" if sample_count > 0 else "insufficient_data",
    )


def _load_provider(db: Session, provider_id: int) -> MachineProvider | None:
    """Load one provider together with its provisioner attachments."""
    return (
        db.query(MachineProvider)
        .options(selectinload(MachineProvider.provisioners))
        .filter(MachineProvider.id == provider_id)
        .one_or_none()
    )


def _scoped_machine_query(db: Session, provider: MachineProvider) -> Query[Machine]:
    """Build the machine query visible to one provider scope."""
    query = db.query(Machine).filter(Machine.platform_id == provider.platform_id)
    provisioner_ids = [provisioner.id for provisioner in provider.provisioners]
    if provisioner_ids:
        query = query.filter(Machine.source_provisioner_id.in_(provisioner_ids))
    return query


def _scoped_machines(db: Session, provider: MachineProvider) -> list[Machine]:
    """Return the machines visible to the provider scope."""
    return _scoped_machine_query(db, provider).order_by(Machine.id.asc()).all()


def _scoped_machine(db: Session, provider: MachineProvider, machine_id: int) -> Machine | None:
    """Return one machine only when it is visible to the provider scope."""
    return _scoped_machine_query(db, provider).filter(Machine.id == machine_id).one_or_none()


def _resolve_machine_id(record: MetricRecord, machines: list[Machine]) -> int | None:
    """Resolve a metric record to a stored machine id."""
    machine_external_id = normalize_external_id(record.machine_external_id)
    hostname = normalize_hostname(record.hostname)
    if record.machine_id is not None:
        return record.machine_id
    if machine_external_id is not None:
        for machine in machines:
            if machine.external_id == machine_external_id:
                return machine.id
    if hostname is not None:
        for machine in machines:
            if machine.hostname == hostname:
                return machine.id
    return None


def _upsert_daily_metric(db: Session, provider: MachineProvider, record: MetricRecord, machines: list[Machine]):
    """Insert or update the daily metric row targeted by one record."""
    metric_code = provider.scope.lower()
    metric_model = metric_model_for_code(metric_code)
    metric_date = record.date or utcnow().date()
    machine_id = _resolve_machine_id(record, machines)
    if machine_id is None:
        return "skipped"

    values = {
        "provider_id": provider.id,
        "machine_id": machine_id,
        "date": metric_date,
        "value": int(record.value),
    }
    query = db.query(metric_model).filter(
        metric_model.provider_id == provider.id,
        metric_model.machine_id == machine_id,
        metric_model.date == metric_date,
    )

    existing = query.one_or_none()
    if existing is None:
        db.add(metric_model(**values))
        return "created"

    for field, value in values.items():
        setattr(existing, field, value)
    return "updated"


def dispatch_enabled_provider_syncs(
    db: Session,
    enqueue_provider: Callable[[int], str],
) -> dict[str, list[int]]:
    """Enqueue one provider dispatcher task per enabled provider."""
    provider_ids = [
        provider_id
        for provider_id, in (
            db.query(MachineProvider.id)
            .filter(MachineProvider.enabled.is_(True))
            .order_by(MachineProvider.id.asc())
            .all()
        )
    ]
    for provider_id in provider_ids:
        enqueue_provider(provider_id)
    return {"providers": provider_ids}


def dispatch_provider_machine_syncs(
    db: Session,
    provider_id: int,
    enqueue_machine_sync: Callable[[int, int], str],
) -> dict[str, int | list[int] | str]:
    """Enqueue one metric collection task per machine visible to a provider."""
    provider = _load_provider(db, provider_id)
    if provider is None:
        return {"provider_id": provider_id, "machines": [], "status": "provider_not_found"}

    now = utcnow()
    provider.last_run_at = now
    provider.last_error = None
    db.commit()
    provider = _load_provider(db, provider_id)
    if provider is None:
        return {"provider_id": provider_id, "machines": [], "status": "provider_not_found"}

    machine_ids = [machine.id for machine in _scoped_machines(db, provider)]
    for machine_id in machine_ids:
        enqueue_machine_sync(provider.id, machine_id)
    return {"provider_id": provider.id, "machines": machine_ids}


def run_provider_machine_collection(db: Session, provider_id: int, machine_id: int) -> dict[str, int | str]:
    """Run one provider collection for a single machine/provider pair."""
    provider = _load_provider(db, provider_id)
    if provider is None:
        return {
            "provider_id": provider_id,
            "machine_id": machine_id,
            "created": 0,
            "updated": 0,
            "skipped": 1,
            "status": "provider_not_found",
        }

    machine = _scoped_machine(db, provider, machine_id)
    if machine is None:
        status = "machine_not_found" if db.get(Machine, machine_id) is None else "machine_out_of_scope"
        return {
            "provider_id": provider.id,
            "machine_id": machine_id,
            "created": 0,
            "updated": 0,
            "skipped": 1,
            "status": status,
        }

    try:
        connector = get_metric_collector(provider.type)
        records = connector.collect(provider, [machine])
        created = 0
        updated = 0
        skipped = 1 if not records else 0
        for record in records:
            result = _upsert_daily_metric(db, provider, record, [machine])
            if result == "created":
                created += 1
            elif result == "updated":
                updated += 1
            elif result == "skipped":
                skipped += 1

        provider.last_success_at = utcnow()
        refresh_machine_optimization(db, machine.id)
        db.commit()
        return {
            "provider_id": provider.id,
            "machine_id": machine.id,
            "created": created,
            "updated": updated,
            "skipped": skipped,
        }
    except Exception as exc:
        db.rollback()
        provider = db.get(MachineProvider, provider_id)
        if provider is not None:
            provider.last_error = sanitize_operational_error(exc)
            db.commit()
        raise
