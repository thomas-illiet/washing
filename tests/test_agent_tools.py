"""Tests for the agent-owned LangChain tool registry."""

from __future__ import annotations

import asyncio
import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from prometheus_client import generate_latest

from app.agent.capabilities import agent_tool_specs, agent_tool_specs_by_category, build_agent_tools
from app.agent.config import AgentSettings, get_agent_settings
from app.agent.main import create_app as create_agent_app


EXPECTED_AGENT_TOOL_NAMES = {
    "platform_list",
    "platform_get",
    "platform_resource_prices_get",
    "platform_summary_get",
    "product_version_get",
    "math_calculate",
    "application_list",
    "application_search",
    "application_get",
    "application_regions_list",
    "application_environments_list",
    "application_machines_by_name_list",
    "application_machines_list",
    "application_stats_get",
    "application_optimizations_list",
    "application_optimization_summary_get",
    "application_capacity_review_get",
    "application_reclaimable_capacity_get",
    "application_decommission_candidates_list",
    "machine_list",
    "machine_search",
    "machine_get",
    "machine_find_by_name",
    "machine_find_by_external_id",
    "machine_identity_resolve",
    "machine_current_capacity_get",
    "machine_reclaimable_capacity_get",
    "machine_capacity_summary_get",
    "machine_capacity_environment_comparison_get",
    "machine_flavor_changes_list",
    "machine_flavor_history_list",
    "machine_flavor_timeline_get",
    "machine_metric_averages_list",
    "machine_metric_freshness_list",
    "machine_metrics_list",
    "machine_metric_history_list",
    "machine_cpu_metric_history_list",
    "machine_ram_metric_history_list",
    "machine_disk_metric_history_list",
    "machine_cpu_metric_summary_get",
    "machine_ram_metric_summary_get",
    "machine_disk_metric_summary_get",
    "machine_metric_and_flavor_timeline_get",
    "machine_latest_metrics_get",
    "machine_optimizations_list",
    "machine_optimization_get",
    "machine_capacity_review_get",
    "machine_decommission_candidate_get",
    "provider_list",
    "provider_get",
    "prometheus_provider_get",
    "dynatrace_provider_get",
    "provider_machines_list",
    "provider_provisioners_list",
    "provisioner_list",
    "provisioner_get",
    "capsule_provisioner_get",
    "dynatrace_provisioner_get",
    "provisioner_machines_list",
    "provisioner_providers_list",
}

AGENT_DIR = Path(__file__).resolve().parents[1] / "app" / "agent"


EXPECTED_AGENT_TOOL_CATEGORIES = {
    "metadata": {
        "product_version_get",
    },
    "platforms": {
        "platform_list",
        "platform_get",
        "platform_resource_prices_get",
        "platform_summary_get",
    },
    "math": {
        "math_calculate",
    },
    "applications": {
        "application_list",
        "application_search",
        "application_get",
        "application_regions_list",
        "application_environments_list",
        "application_machines_by_name_list",
        "application_machines_list",
        "application_stats_get",
        "application_optimizations_list",
        "application_optimization_summary_get",
        "application_capacity_review_get",
        "application_reclaimable_capacity_get",
        "application_decommission_candidates_list",
    },
    "machines": {
        "machine_list",
        "machine_search",
        "machine_get",
        "machine_find_by_name",
        "machine_find_by_external_id",
        "machine_identity_resolve",
        "machine_current_capacity_get",
        "machine_reclaimable_capacity_get",
        "machine_capacity_summary_get",
        "machine_capacity_environment_comparison_get",
        "machine_flavor_changes_list",
        "machine_flavor_history_list",
        "machine_flavor_timeline_get",
        "machine_metric_averages_list",
        "machine_metric_freshness_list",
        "machine_metrics_list",
        "machine_metric_history_list",
        "machine_cpu_metric_history_list",
        "machine_ram_metric_history_list",
        "machine_disk_metric_history_list",
        "machine_cpu_metric_summary_get",
        "machine_ram_metric_summary_get",
        "machine_disk_metric_summary_get",
        "machine_metric_and_flavor_timeline_get",
        "machine_latest_metrics_get",
        "machine_optimizations_list",
        "machine_optimization_get",
        "machine_capacity_review_get",
        "machine_decommission_candidate_get",
        "provider_list",
        "provider_get",
        "prometheus_provider_get",
        "dynatrace_provider_get",
        "provider_machines_list",
        "provider_provisioners_list",
        "provisioner_list",
        "provisioner_get",
        "capsule_provisioner_get",
        "dynatrace_provisioner_get",
        "provisioner_machines_list",
        "provisioner_providers_list",
    },
}


class LiveServer:
    """Run an ASGI app on a live local TCP port for HTTP client tests."""

    def __init__(self, app: FastAPI) -> None:
        """Configure the live server with a free local port."""
        self.app = app
        self.host = "127.0.0.1"
        self.port = _free_tcp_port()
        self._server = uvicorn.Server(uvicorn.Config(app, host=self.host, port=self.port, log_level="error"))
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    @property
    def base_url(self) -> str:
        """Return the public URL of the live test server."""
        return f"http://{self.host}:{self.port}"

    def __enter__(self) -> "LiveServer":
        """Start the server and wait for readiness."""
        self._thread.start()
        deadline = time.time() + 10
        while time.time() < deadline:
            if self._server.started:
                return self
            if not self._thread.is_alive():
                raise RuntimeError("test server stopped before startup completed")
            time.sleep(0.05)
        raise RuntimeError("timed out while waiting for the test server to start")

    def __exit__(self, *_exc_info: object) -> None:
        """Stop the live server cleanly."""
        self._server.should_exit = True
        self._thread.join(timeout=10)


def test_agent_tool_registry_exposes_expected_tools() -> None:
    """The agent should own the full read-only product tool surface."""
    assert {spec.name for spec in agent_tool_specs()} == EXPECTED_AGENT_TOOL_NAMES


def test_agent_capability_directories_avoid_tool_word() -> None:
    """Agent source directories should avoid tool naming for human-debuggable structure."""
    offending = [
        path.relative_to(AGENT_DIR)
        for path in AGENT_DIR.rglob("*")
        if path.is_dir() and "tool" in path.name.lower()
    ]

    assert offending == []


def test_agent_capability_specs_live_in_matching_modules() -> None:
    """Each callable capability should be defined in a module named after its tool."""
    mismatches = {
        spec.name: spec.handler.__module__
        for spec in agent_tool_specs()
        if not spec.handler.__module__.rsplit(".", 1)[-1].endswith(spec.name)
    }

    assert mismatches == {}


def test_agent_tool_registry_groups_tools_by_category() -> None:
    """Tool specs should expose stable top-level categories and machine subcategories."""
    grouped_specs = agent_tool_specs_by_category()

    assert set(grouped_specs) == set(EXPECTED_AGENT_TOOL_CATEGORIES)
    for category, expected_names in EXPECTED_AGENT_TOOL_CATEGORIES.items():
        assert {spec.name for spec in grouped_specs[category]} == expected_names

    machine_category_paths = {spec.name: spec.category_path for spec in grouped_specs["machines"]}
    application_category_paths = {spec.name: spec.category_path for spec in grouped_specs["applications"]}
    assert application_category_paths["application_list"] == "applications.catalog"
    assert application_category_paths["application_machines_by_name_list"] == "applications.catalog"
    assert application_category_paths["application_capacity_review_get"] == "applications.capacity"
    assert application_category_paths["application_decommission_candidates_list"] == "applications.capacity"
    assert application_category_paths["application_optimization_summary_get"] == "applications.optimizations"
    assert {spec.name: spec.category_path for spec in grouped_specs["math"]}["math_calculate"] == "math"
    assert machine_category_paths["machine_list"] == "machines.inventory"
    assert machine_category_paths["machine_capacity_review_get"] == "machines.capacity"
    assert machine_category_paths["machine_capacity_summary_get"] == "machines.capacity"
    assert machine_category_paths["machine_capacity_environment_comparison_get"] == "machines.capacity"
    assert machine_category_paths["machine_decommission_candidate_get"] == "machines.capacity"
    assert machine_category_paths["machine_flavor_changes_list"] == "machines.flavors"
    assert machine_category_paths["machine_flavor_history_list"] == "machines.flavors"
    assert machine_category_paths["machine_metric_averages_list"] == "machines.metrics"
    assert machine_category_paths["machine_metric_freshness_list"] == "machines.metrics"
    assert machine_category_paths["machine_metrics_list"] == "machines.metrics"
    assert machine_category_paths["machine_optimization_get"] == "machines.optimizations"
    assert machine_category_paths["provider_list"] == "machines.providers"
    assert machine_category_paths["provisioner_list"] == "machines.provisioners"


def test_langchain_tools_include_category_metadata() -> None:
    """Built LangChain tools should carry category tags for callbacks and tracing."""
    tool = _tool("machine_capacity_review_get", "http://api.test")

    assert tool.tags is not None
    assert "category:machines" in tool.tags
    assert "subcategory:capacity" in tool.tags
    assert tool.metadata == {
        "category": "machines",
        "subcategory": "capacity",
        "category_path": "machines.capacity",
    }

    application_tool = _tool("application_capacity_review_get", "http://api.test")
    assert application_tool.tags is not None
    assert "category:applications" in application_tool.tags
    assert "subcategory:capacity" in application_tool.tags
    assert application_tool.metadata == {
        "category": "applications",
        "subcategory": "capacity",
        "category_path": "applications.capacity",
    }

    math_tool = _tool("math_calculate", "http://api.test")
    assert math_tool.tags is not None
    assert "category:math" in math_tool.tags
    assert math_tool.metadata == {
        "category": "math",
        "subcategory": None,
        "category_path": "math",
    }

    platform_resource_prices_tool = _tool("platform_resource_prices_get", "http://api.test")
    assert platform_resource_prices_tool.tags is not None
    assert "category:platforms" in platform_resource_prices_tool.tags
    assert platform_resource_prices_tool.metadata == {
        "category": "platforms",
        "subcategory": None,
        "category_path": "platforms",
    }


def test_math_calculate_tool_handles_arithmetic_and_conversions() -> None:
    """The math tool should evaluate deterministic arithmetic."""
    tool = _tool("math_calculate", "http://api.test")
    payload = asyncio.run(tool.ainvoke({"expression": "(4096 / 1024) * 1.15", "precision": 2}))

    assert payload["status"] == "success"
    assert payload["message"] == "Calculation loaded."
    assert payload["data"] == {"expression": "(4096 / 1024) * 1.15", "result": 4.6, "precision": 2}
    assert payload["pagination"] is None
    assert payload["error"] is None


def test_math_calculate_tool_handles_statistics() -> None:
    """The math tool should expose basic statistics over numeric lists."""
    tool = _tool("math_calculate", "http://api.test")
    cases = {
        "min(values)": 10,
        "max(values)": 40,
        "sum(values)": 100,
        "count(values)": 4,
        "mean(values)": 25,
        "median(values)": 25,
        "percentile(values, 75)": 32.5,
    }

    for expression, expected in cases.items():
        payload = asyncio.run(tool.ainvoke({"expression": expression, "variables": {"values": [10, 20, 30, 40]}}))
        assert payload["status"] == "success"
        assert payload["data"]["result"] == expected


def test_math_calculate_tool_handles_variables() -> None:
    """The math tool should use numeric variables supplied by the caller."""
    tool = _tool("math_calculate", "http://api.test")
    payload = asyncio.run(
        tool.ainvoke(
            {
                "expression": "(cpu_used / cpu_allocated) * 100",
                "variables": {"cpu_used": 3, "cpu_allocated": 8},
                "precision": 3,
            }
        )
    )

    assert payload["status"] == "success"
    assert payload["data"]["result"] == 37.5


def test_math_calculate_tool_rejects_unsafe_or_invalid_expressions() -> None:
    """The math tool should fail safely for unsupported syntax and invalid arithmetic."""
    tool = _tool("math_calculate", "http://api.test")
    oversized_list = ",".join("1" for _ in range(101))
    cases = [
        ("__import__('os')", {}, "unsupported function"),
        ("values.__class__", {"values": [1, 2, 3]}, "unsupported expression element"),
        ("missing + 1", {}, "unknown variable"),
        ("1 / 0", {}, "division by zero"),
        (f"sum([{oversized_list}])", {}, "lists cannot contain more than 100 values"),
    ]

    for expression, variables, expected_error in cases:
        payload = asyncio.run(tool.ainvoke({"expression": expression, "variables": variables}))
        assert payload["status"] == "failed"
        assert payload["message"] == "Calculation load failed."
        assert payload["data"] == {}
        assert payload["pagination"] is None
        assert expected_error in payload["error"]


def test_agent_tool_forwards_authorization_and_wraps_paginated_response() -> None:
    """Direct agent tools should relay Authorization and return the common envelope."""
    app = FastAPI()
    seen_authorization: list[str | None] = []

    @app.get("/v1/platforms")
    async def list_platforms(request: Request) -> JSONResponse:
        seen_authorization.append(request.headers.get("authorization"))
        return JSONResponse({"items": [{"id": 7, "name": "MAIN"}], "offset": 0, "limit": 1, "total": 1})

    with LiveServer(app) as server:
        tool = _tool("platform_list", server.base_url, authorization="Bearer user-token")
        payload = asyncio.run(tool.ainvoke({"page_size": 1}))

    assert seen_authorization == ["Bearer user-token"]
    assert payload["status"] == "success"
    assert payload["message"] == "Platforms listed."
    assert payload["data"] == {"items": [{"id": 7, "name": "MAIN"}], "offset": 0}
    assert payload["pagination"] == {"cursor": None, "page_size": 1, "total": 1}
    assert payload["error"] is None


def test_platform_resource_prices_tool_calls_platform_endpoint() -> None:
    """The platform resource prices tool should call the platform API endpoint."""
    app = FastAPI()
    seen_authorization: list[str | None] = []

    @app.get("/v1/platforms/{platform_id}/resource-prices")
    async def resource_prices(platform_id: int, request: Request) -> JSONResponse:
        seen_authorization.append(request.headers.get("authorization"))
        return JSONResponse(
            {"platform_id": platform_id, "cpu_core_price": 12.5, "ram_gb_price": 3.25, "disk_gb_price": 0.08}
        )

    with LiveServer(app) as server:
        tool = _tool("platform_resource_prices_get", server.base_url, authorization="Bearer user-token")
        payload = asyncio.run(tool.ainvoke({"platform_id": 7}))

    assert seen_authorization == ["Bearer user-token"]
    assert payload["status"] == "success"
    assert payload["message"] == "Platform resource prices loaded."
    assert payload["data"] == {"platform_id": 7, "cpu_core_price": 12.5, "ram_gb_price": 3.25, "disk_gb_price": 0.08}
    assert payload["pagination"] is None
    assert payload["error"] is None


def test_agent_tool_surfaces_bounded_downstream_errors() -> None:
    """Downstream API errors should be converted to safe failed envelopes."""
    app = FastAPI()

    @app.get("/v1/platforms/{_platform_id}")
    async def get_platform() -> JSONResponse:
        return JSONResponse({"detail": "platform unavailable"}, status_code=503)

    with LiveServer(app) as server:
        tool = _tool("platform_get", server.base_url)
        payload = asyncio.run(tool.ainvoke({"platform_id": 7}))

    assert payload["status"] == "failed"
    assert payload["message"] == "Platform load failed."
    assert "503" in payload["error"]
    assert "platform unavailable" in payload["error"]


def test_application_machines_by_name_tool_lists_without_environment() -> None:
    """Application machine name lookups should not force an environment filter."""
    app = FastAPI()
    seen_query: dict[str, str] = {}

    @app.get("/v1/applications/machines")
    async def list_application_machines_by_name(request: Request) -> JSONResponse:
        seen_query.update(dict(request.query_params))
        return JSONResponse(
            {
                "items": [{"id": 42, "hostname": "CHECKOUT-01"}],
                "offset": int(request.query_params["offset"]),
                "limit": int(request.query_params["limit"]),
                "total": 1,
            }
        )

    with LiveServer(app) as server:
        tool = _tool("application_machines_by_name_list", server.base_url)
        schema = tool.args_schema.model_json_schema()
        payload = asyncio.run(tool.ainvoke({"name": "checkout", "page_size": 10}))

    assert schema["required"] == ["name"]
    assert "environment" in schema["properties"]
    assert payload["status"] == "success"
    assert payload["data"] == {"items": [{"name": "CHECKOUT-01", "id": 42, "hostname": "CHECKOUT-01"}], "offset": 0}
    assert payload["pagination"] == {"cursor": None, "page_size": 10, "total": 1}
    assert seen_query == {"name": "checkout", "offset": "0", "limit": "10"}


def test_application_capacity_review_tool_loads_composite_reads() -> None:
    """Application review tools should keep working after the application tool split."""
    app = FastAPI()

    @app.get("/v1/applications/{application_id}")
    async def get_application(application_id: int) -> JSONResponse:
        return JSONResponse({"id": application_id, "name": "billing"})

    @app.get("/v1/applications/{application_id}/stats")
    async def get_application_stats(application_id: int, window_days: int) -> JSONResponse:
        return JSONResponse({"application_id": application_id, "window_days": window_days, "cpu": {"average": 42}})

    @app.get("/v1/applications/{application_id}/optimizations/summary")
    async def get_application_optimizations(application_id: int) -> JSONResponse:
        return JSONResponse({"application": {"id": application_id}, "optimization_count": 3})

    @app.get("/v1/applications/{application_id}/machines")
    async def list_application_machines(application_id: int, request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "items": [{"id": 99, "application_id": application_id, "hostname": "BILLING-01"}],
                "offset": 0,
                "limit": int(request.query_params["limit"]),
                "total": 1,
            }
        )

    with LiveServer(app) as server:
        tool = _tool("application_capacity_review_get", server.base_url)
        payload = asyncio.run(
            tool.ainvoke({"application_id": 12, "window_days": 15, "machine_page_size": 2})
        )

    assert payload["status"] == "success"
    assert payload["data"]["application"] == {"id": 12, "name": "billing"}
    assert payload["data"]["stats"]["window_days"] == 15
    assert payload["data"]["optimizations"]["optimization_count"] == 3
    assert payload["data"]["machines"] == {
        "items": [{"name": "BILLING-01", "id": 99, "application_id": 12, "hostname": "BILLING-01"}],
        "offset": 0,
        "limit": 2,
        "total": 1,
    }


def test_machine_metric_summary_tool_uses_split_metric_support() -> None:
    """Metric summary tools should still summarize API samples after the metric split."""
    app = FastAPI()

    @app.get("/v1/machines/{machine_id}/metrics")
    async def list_machine_metrics(machine_id: int, request: Request) -> JSONResponse:
        assert machine_id == 7
        assert request.query_params["type"] == "cpu"
        assert request.query_params["limit"] == "3"
        return JSONResponse(
            {
                "items": [
                    {"date": "2026-05-17", "value": 30},
                    {"date": "2026-05-18", "value": 60},
                    {"date": "2026-05-19", "value": 90},
                ],
                "offset": 0,
                "limit": 3,
                "total": 3,
            }
        )

    with LiveServer(app) as server:
        tool = _tool("machine_cpu_metric_summary_get", server.base_url)
        payload = asyncio.run(tool.ainvoke({"machine_id": 7, "sample_limit": 3}))

    assert payload["status"] == "success"
    assert payload["data"]["metric_type"] == "cpu"
    assert payload["data"]["sample_count"] == 3
    assert payload["data"]["average"] == 60
    assert payload["data"]["peak"] == 90
    assert payload["data"]["first_date"] == "2026-05-17"
    assert payload["data"]["last_date"] == "2026-05-19"


def test_machine_decommission_candidate_tool_defaults_to_cpu_window_and_threshold() -> None:
    """Machine decommission analysis should call the CPU average endpoint with v1 defaults."""
    app = FastAPI()
    seen_query: dict[str, str] = {}

    @app.get("/v1/machines/{machine_id}/metrics/average")
    async def get_machine_metric_average(machine_id: int, request: Request) -> JSONResponse:
        assert machine_id == 42
        seen_query.update(dict(request.query_params))
        return JSONResponse(
            {
                "machine": {"id": machine_id, "hostname": "STALE-01"},
                "metric_type": "cpu",
                "unit": "percent",
                "start_date": "2026-05-01",
                "end_date": "2026-05-30",
                "sample_count": 0,
                "average_usage_percent": None,
                "minimum_usage_percent": None,
                "peak_usage_percent": None,
                "threshold_percent": 5,
                "below_threshold": False,
                "status": "insufficient_data",
            }
        )

    with LiveServer(app) as server:
        tool = _tool("machine_decommission_candidate_get", server.base_url)
        payload = asyncio.run(tool.ainvoke({"machine_id": 42}))

    assert payload["status"] == "success"
    assert seen_query == {"type": "cpu", "window_days": "30", "threshold_percent": "5.0"}
    assert payload["data"]["candidate"] is False
    assert payload["data"]["reason"] == "insufficient_data"
    assert payload["data"]["machine"]["name"] == "STALE-01"


def test_application_decommission_candidates_tool_lists_cpu_candidates() -> None:
    """Application decommission analysis should list CPU candidates through the API."""
    app = FastAPI()
    seen_query: dict[str, str] = {}

    @app.get("/v1/applications/{application_id}/machines/metrics/averages")
    async def list_application_machine_metric_averages(application_id: int, request: Request) -> JSONResponse:
        assert application_id == 7
        seen_query.update(dict(request.query_params))
        return JSONResponse(
            {
                "items": [
                    {
                        "machine": {"id": 101, "hostname": "CHECKOUT-IDLE-01"},
                        "metric_type": "cpu",
                        "unit": "percent",
                        "start_date": "2026-05-01",
                        "end_date": "2026-05-30",
                        "sample_count": 3,
                        "average_usage_percent": 4.5,
                        "minimum_usage_percent": 2,
                        "peak_usage_percent": 6,
                        "threshold_percent": 5,
                        "below_threshold": True,
                        "status": "ok",
                    }
                ],
                "offset": 0,
                "limit": int(request.query_params["limit"]),
                "total": 1,
            }
        )

    with LiveServer(app) as server:
        tool = _tool("application_decommission_candidates_list", server.base_url)
        payload = asyncio.run(tool.ainvoke({"application_id": 7, "page_size": 10}))

    assert payload["status"] == "success"
    assert seen_query["type"] == "cpu"
    assert seen_query["window_days"] == "30"
    assert seen_query["threshold_percent"] == "5.0"
    assert seen_query["below_threshold_only"].lower() == "true"
    assert seen_query["offset"] == "0"
    assert seen_query["limit"] == "10"
    assert payload["pagination"] == {"cursor": None, "page_size": 10, "total": 1}
    assert payload["data"]["items"][0]["candidate"] is True
    assert payload["data"]["items"][0]["reason"] == "average_cpu_below_or_equal_threshold"
    assert payload["data"]["items"][0]["machine"]["name"] == "CHECKOUT-IDLE-01"


def test_agent_tool_calls_emit_observability_metrics(monkeypatch) -> None:
    """Agent tool calls should emit Prometheus metrics."""
    monkeypatch.setenv("AGENT_PROMETHEUS_ENABLED", "true")
    get_agent_settings.cache_clear()
    app = FastAPI()

    @app.get("/v1/utilities/version")
    async def product_version() -> JSONResponse:
        return JSONResponse({"commit_id": "abc", "build_date": "2026-05-19T00:00:00Z", "version_number": "0.1.0"})

    with LiveServer(app) as server:
        tool = _tool("product_version_get", server.base_url)
        payload = asyncio.run(tool.ainvoke({}))

    metrics = generate_latest().decode()
    scrape = TestClient(create_agent_app()).get("/metrics")
    assert payload["status"] == "success"
    assert "agent_tool_calls_total" in metrics
    assert 'tool_name="product_version_get"' in metrics
    assert "agent_tool_duration_seconds_count" in metrics
    assert scrape.status_code == 200
    assert "agent_tool_calls_total" in scrape.text
    assert 'tool_name="product_version_get"' in scrape.text
    get_agent_settings.cache_clear()


def _tool(name: str, base_url: str, authorization: str | None = None):
    """Build one request-scoped tool by name."""
    settings = AgentSettings(agent_api_base_url=base_url, agent_llm_model="test-model", agent_llm_api_key="")
    tools = build_agent_tools(settings, authorization)
    return next(tool for tool in tools if tool.name == name)


def _free_tcp_port() -> int:
    """Return an available local TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        return int(sock.getsockname()[1])
