"""Prometheus metrics exposed by the API, agent, and Celery runtimes."""

from time import perf_counter
from typing import Literal

from celery.signals import beat_init, task_postrun, task_prerun, worker_ready, worker_shutdown
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest, start_http_server
from starlette.requests import Request
from starlette.responses import Response

from internal.infra.config.settings import get_settings


HTTP_REQUESTS_TOTAL = Counter(
    "api_http_requests_total",
    "Total API HTTP requests.",
    ["method", "route", "status_code"],
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "api_http_request_duration_seconds",
    "API HTTP request duration in seconds.",
    ["method", "route"],
)
HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "api_http_requests_in_progress",
    "API HTTP requests currently being processed.",
    ["method"],
)
AGENT_HTTP_REQUESTS_TOTAL = Counter(
    "agent_http_requests_total",
    "Total agent HTTP requests.",
    ["method", "route", "status_code"],
)
AGENT_HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "agent_http_request_duration_seconds",
    "Agent HTTP request duration in seconds.",
    ["method", "route"],
)

CELERY_TASKS_TOTAL = Counter(
    "celery_tasks_total",
    "Total Celery task executions by final state.",
    ["task_name", "state"],
)
CELERY_TASK_DURATION_SECONDS = Histogram(
    "celery_task_duration_seconds",
    "Celery task duration in seconds.",
    ["task_name"],
)
CELERY_TASKS_IN_PROGRESS = Gauge(
    "celery_tasks_in_progress",
    "Celery tasks currently running.",
    ["task_name"],
)
CELERY_WORKER_UP = Gauge(
    "celery_worker_up",
    "Whether the Celery worker metrics process is running.",
)
CELERY_BEAT_UP = Gauge(
    "celery_beat_up",
    "Whether the Celery beat metrics process is running.",
)
AGENT_TOOL_CALLS_TOTAL = Counter(
    "agent_tool_calls_total",
    "Total agent tool calls by tool and envelope status.",
    ["tool_name", "status"],
)
AGENT_TOOL_DURATION_SECONDS = Histogram(
    "agent_tool_duration_seconds",
    "Agent tool call duration in seconds.",
    ["tool_name", "status"],
)
AGENT_CHAT_REQUESTS_TOTAL = Counter(
    "agent_chat_requests_total",
    "Total agent chat executions by mode and final status.",
    ["mode", "status", "failure_category"],
)
AGENT_CHAT_DURATION_SECONDS = Histogram(
    "agent_chat_duration_seconds",
    "Agent chat execution duration in seconds.",
    ["mode", "status", "failure_category"],
)
AGENT_CHAT_IN_PROGRESS = Gauge(
    "agent_chat_in_progress",
    "Agent chat executions currently running.",
    ["mode"],
)

_TASK_START_TIMES: dict[str, float] = {}
_CELERY_SIGNALS_REGISTERED = False
_CELERY_METRICS_SERVER_STARTED = False


def prometheus_response() -> Response:
    """Return the Prometheus scrape payload."""
    return Response(content=generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


def route_template(request: Request) -> str:
    """Resolve the templated route path used for HTTP metrics labels."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if path is not None:
        return path
    return "__unmatched__"


def observe_api_request(method: str, route: str, status_code: int, duration_seconds: float) -> None:
    """Record one completed API request in Prometheus metrics."""
    labels = {"method": method, "route": route, "status_code": str(status_code)}
    HTTP_REQUESTS_TOTAL.labels(**labels).inc()
    HTTP_REQUEST_DURATION_SECONDS.labels(method=method, route=route).observe(duration_seconds)


def observe_agent_http_request(method: str, route: str, status_code: int, duration_seconds: float) -> None:
    """Record one completed agent HTTP request in Prometheus metrics."""
    labels = {"method": method, "route": route, "status_code": str(status_code)}
    AGENT_HTTP_REQUESTS_TOTAL.labels(**labels).inc()
    AGENT_HTTP_REQUEST_DURATION_SECONDS.labels(method=method, route=route).observe(duration_seconds)


def observe_agent_tool_call(tool_name: str, status: str, duration_seconds: float) -> None:
    """Record one completed agent tool call in Prometheus metrics."""
    AGENT_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, status=status).inc()
    AGENT_TOOL_DURATION_SECONDS.labels(tool_name=tool_name, status=status).observe(duration_seconds)


def start_agent_chat_request(mode: str) -> None:
    """Mark one active agent chat execution."""
    AGENT_CHAT_IN_PROGRESS.labels(mode=mode).inc()


def finish_agent_chat_request(mode: str, status: str, failure_category: str, duration_seconds: float) -> None:
    """Record one completed agent chat execution."""
    AGENT_CHAT_IN_PROGRESS.labels(mode=mode).dec()
    labels = {"mode": mode, "status": status, "failure_category": failure_category}
    AGENT_CHAT_REQUESTS_TOTAL.labels(**labels).inc()
    AGENT_CHAT_DURATION_SECONDS.labels(**labels).observe(duration_seconds)


async def prometheus_http_middleware(request: Request, call_next):
    """Middleware that records HTTP request metrics for business routes."""
    settings = get_settings()
    if not settings.prometheus_api_enabled or request.url.path == settings.prometheus_api_path:
        return await call_next(request)

    started_at = perf_counter()
    status_code = 500
    HTTP_REQUESTS_IN_PROGRESS.labels(method=request.method).inc()
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        HTTP_REQUESTS_IN_PROGRESS.labels(method=request.method).dec()
        observe_api_request(
            method=request.method,
            route=route_template(request),
            status_code=status_code,
            duration_seconds=perf_counter() - started_at,
        )


async def agent_prometheus_http_middleware(request: Request, call_next):
    """Middleware that records HTTP request metrics for agent routes."""
    settings = getattr(request.app.state, "agent_settings", None)
    if settings is None or not settings.agent_prometheus_enabled or request.url.path == settings.agent_prometheus_path:
        return await call_next(request)

    started_at = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        observe_agent_http_request(
            method=request.method,
            route=route_template(request),
            status_code=status_code,
            duration_seconds=perf_counter() - started_at,
        )


def configure_celery_prometheus() -> None:
    """Register Celery signal handlers used to emit Prometheus metrics."""
    global _CELERY_SIGNALS_REGISTERED
    if _CELERY_SIGNALS_REGISTERED:
        return

    @worker_ready.connect(weak=False)
    def _start_worker_metrics_server(**_: object) -> None:
        """Expose worker Prometheus metrics when the Celery worker starts."""
        start_celery_metrics_server("worker")

    @beat_init.connect(weak=False)
    def _start_beat_metrics_server(**_: object) -> None:
        """Expose beat Prometheus metrics when the scheduler process starts."""
        start_celery_metrics_server("beat")

    @worker_shutdown.connect(weak=False)
    def _mark_worker_down(**_: object) -> None:
        """Mark the worker liveness gauge as down during shutdown."""
        CELERY_WORKER_UP.set(0)

    @task_prerun.connect(weak=False)
    def _record_task_start(task_id: str | None = None, task: object | None = None, **_: object) -> None:
        """Track task start time and increment the in-progress gauge."""
        task_name = getattr(task, "name", "unknown")
        if task_id is not None:
            _TASK_START_TIMES[task_id] = perf_counter()
        CELERY_TASKS_IN_PROGRESS.labels(task_name=task_name).inc()

    @task_postrun.connect(weak=False)
    def _record_task_finish(
        task_id: str | None = None,
        task: object | None = None,
        state: str | None = None,
        **_: object,
    ) -> None:
        """Record task completion counters, duration, and in-progress state."""
        task_name = getattr(task, "name", "unknown")
        started_at = _TASK_START_TIMES.pop(task_id, None) if task_id is not None else None
        if started_at is not None:
            CELERY_TASK_DURATION_SECONDS.labels(task_name=task_name).observe(perf_counter() - started_at)
        CELERY_TASKS_TOTAL.labels(task_name=task_name, state=state or "UNKNOWN").inc()
        CELERY_TASKS_IN_PROGRESS.labels(task_name=task_name).dec()

    _CELERY_SIGNALS_REGISTERED = True


def start_celery_metrics_server(runtime: Literal["worker", "beat"]) -> None:
    """Start the shared Prometheus HTTP server for a Celery runtime."""
    global _CELERY_METRICS_SERVER_STARTED
    settings = get_settings()
    if not settings.celery_prometheus_enabled:
        return

    if runtime == "worker":
        CELERY_WORKER_UP.set(1)
    else:
        CELERY_BEAT_UP.set(1)

    if _CELERY_METRICS_SERVER_STARTED:
        return

    start_http_server(settings.celery_prometheus_port)
    _CELERY_METRICS_SERVER_STARTED = True
