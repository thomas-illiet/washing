"""Tests for the dedicated LangChain agent service."""

from __future__ import annotations

from collections.abc import AsyncIterator
import json
import socket
from typing import Any

from fastapi.testclient import TestClient

from app.agent.config.settings import AgentSettings, get_agent_settings
from app.agent.core.service import AgentService
from app.agent.core.types import ProgressCallback
from app.agent.langchain.prompts import REFLECTION_PROMPT, SYSTEM_PROMPT
from app.agent.main import create_app


class FakeMessage:
    """Minimal LangChain-like message used by agent tests."""

    def __init__(self, content: str, tool_calls: list[dict[str, Any]] | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls or []


class FakeToolMessage:
    """Minimal LangChain-like tool result message used by agent tests."""

    type = "tool"

    def __init__(self, content: dict[str, Any], *, name: str, tool_call_id: str) -> None:
        self.content = json.dumps(content)
        self.name = name
        self.tool_call_id = tool_call_id
        self.tool_calls: list[dict[str, Any]] = []


class FakeRunner:
    """Fake LangChain runner for deterministic tests."""

    async def ainvoke(self, _payload: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "messages": [
                FakeMessage(
                    "",
                    [
                        {
                            "id": "call_capacity_1",
                            "name": "machine_capacity_review_get",
                            "args": {"machine_id": 42, "token": "secret-token"},
                        }
                    ],
                ),
                FakeToolMessage(
                    {
                        "status": "success",
                        "message": "Machine capacity review loaded.",
                        "data": {
                            "machine_id": 42,
                            "hostname": "vm-42",
                            "secret": "hidden-result-secret",
                        },
                        "pagination": None,
                        "error": None,
                    },
                    name="machine_capacity_review_get",
                    tool_call_id="call_capacity_1",
                ),
                FakeMessage("La machine peut recuperer 2 CPU."),
            ]
        }

    async def astream(
        self,
        _payload: dict[str, Any],
        stream_mode: str | list[str] | None = None,
        config: dict[str, Any] | None = None,
    ) -> AsyncIterator[tuple[FakeMessage | FakeToolMessage, dict[str, str]]]:
        yield FakeMessage(
            "",
            [
                {
                    "id": "call_capacity_1",
                    "name": "machine_capacity_review_get",
                    "args": {"machine_id": 42, "token": "secret-token"},
                }
            ],
        ), {"langgraph_node": "model"}
        yield FakeToolMessage(
            {
                "status": "success",
                "message": "Machine capacity review loaded.",
                "data": {
                    "machine_id": 42,
                    "hostname": "vm-42",
                    "secret": "hidden-result-secret",
                },
                "pagination": None,
                "error": None,
            },
            name="machine_capacity_review_get",
            tool_call_id="call_capacity_1",
        ), {"langgraph_node": "tools"}
        yield FakeMessage("Capacity "), {"langgraph_node": "model"}
        yield FakeMessage("looks good."), {"langgraph_node": "model"}


class DuplicateToolRunner(FakeRunner):
    """Fake runner that calls the same tool twice for trace ordering tests."""

    async def ainvoke(self, _payload: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "messages": [
                FakeMessage(
                    "",
                    [
                        {
                            "id": "call_capacity_1",
                            "name": "machine_capacity_review_get",
                            "args": {"machine_id": 42},
                        }
                    ],
                ),
                FakeToolMessage(
                    {
                        "status": "success",
                        "message": "Machine capacity review loaded.",
                        "data": {"machine_id": 42, "hostname": "vm-42"},
                    },
                    name="machine_capacity_review_get",
                    tool_call_id="call_capacity_1",
                ),
                FakeMessage(
                    "",
                    [
                        {
                            "id": "call_capacity_2",
                            "name": "machine_capacity_review_get",
                            "args": {"machine_id": 43},
                        }
                    ],
                ),
                FakeToolMessage(
                    {
                        "status": "failed",
                        "message": "Machine capacity review failed.",
                        "data": {},
                        "error": "resource_not_found",
                    },
                    name="machine_capacity_review_get",
                    tool_call_id="call_capacity_2",
                ),
                FakeMessage("One review succeeded and one failed."),
            ]
        }


class FakeRunnerFactory:
    """Fake factory that records authorization forwarding."""

    def __init__(self) -> None:
        self.calls = 0
        self.authorization: str | None = None

    async def create(self, authorization: str | None, progress: ProgressCallback) -> FakeRunner:
        self.calls += 1
        self.authorization = authorization
        await progress("Loaded fake agent tools.")
        return FakeRunner()


class DuplicateToolRunnerFactory(FakeRunnerFactory):
    """Fake factory that returns a duplicate-tool runner."""

    async def create(self, authorization: str | None, progress: ProgressCallback) -> FakeRunner:
        self.calls += 1
        self.authorization = authorization
        await progress("Loaded fake agent tools.")
        return DuplicateToolRunner()


class FailingRunnerFactory:
    """Fake factory that raises an OpenAI-like failure."""

    async def create(self, _authorization: str | None, _progress: ProgressCallback) -> FakeRunner:
        raise OpenAILikeError("connection failed")


class ClientCleanupBugRunnerFactory:
    """Fake factory that raises the OpenAI/httpx cleanup AttributeError shape."""

    async def create(self, _authorization: str | None, _progress: ProgressCallback) -> FakeRunner:
        raise AttributeError("'_SyncHttpxClientWrapper' object has no attribute '_state'")


class OpenAILikeError(RuntimeError):
    """Test exception classified as an LLM provider failure."""


OpenAILikeError.__module__ = "openai"


def _settings() -> AgentSettings:
    return AgentSettings(
        agent_api_base_url="http://api.test",
        agent_llm_model="test-model",
        agent_llm_api_key="",
    )


def _client(factory: FakeRunnerFactory) -> TestClient:
    get_agent_settings.cache_clear()
    service = AgentService(_settings(), runner_factory=factory)
    return TestClient(create_app(agent_service=service))


def test_agent_prompt_guides_business_tool_use_without_language_detection() -> None:
    """The agent prompt should improve tool selection without reintroducing language detection."""
    prompt = f"{SYSTEM_PROMPT}\n\n{REFLECTION_PROMPT}"

    assert "Answer in the language" not in prompt
    assert "latest message" not in prompt
    assert "Resolve ambiguous machine or application identifiers" in prompt
    assert "Prefer capacity review tools" in prompt
    assert "Prefer decommission candidate tools" in prompt
    assert "CPU-only" in prompt
    assert "Prefer optimization summary/detail tools" in prompt
    assert "Use math_calculate for exact arithmetic" in prompt
    assert "Do not require an environment" in prompt
    assert "use the machine name/hostname as the" in prompt
    assert "Do not present raw machine ids" in prompt
    assert "Keep raw JSON out of the final answer" in prompt
    assert "When decommission candidates are involved" in prompt


def test_agent_chat_returns_answer_with_controlled_reflection() -> None:
    """The JSON endpoint should invoke the agent and expose bounded audit metadata."""
    factory = FakeRunnerFactory()
    client = _client(factory)

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Combien de CPU recuperer pour la machine 42 ?"}]},
        headers={"Authorization": "Bearer user-token"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["message"] == "La machine peut recuperer 2 CPU."
    tool_call = payload["tool_calls"][0]
    assert tool_call["id"] == "call_capacity_1"
    assert tool_call["name"] == "machine_capacity_review_get"
    assert tool_call["category"] == "machines"
    assert tool_call["category_path"] == "machines.capacity"
    assert tool_call["arguments"] == {"machine_id": 42, "token": "[redacted]"}
    assert tool_call["status"] == "success"
    assert tool_call["message"] == "Machine capacity review loaded."
    assert tool_call["result_summary"]["data"]["sample"] == {"machine_id": 42, "hostname": "vm-42"}
    assert "secret-token" not in response.text
    assert "hidden-result-secret" not in response.text
    assert payload["reflection"][0]["stage"] == "control"
    assert factory.calls == 1
    assert factory.authorization == "Bearer user-token"


def test_agent_chat_preserves_duplicate_tool_calls_in_order() -> None:
    """Repeated calls to the same tool should stay visible as separate trace entries."""
    client = _client(DuplicateToolRunnerFactory())

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machines 42 and 43"}]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert [tool_call["id"] for tool_call in payload["tool_calls"]] == ["call_capacity_1", "call_capacity_2"]
    assert [tool_call["name"] for tool_call in payload["tool_calls"]] == [
        "machine_capacity_review_get",
        "machine_capacity_review_get",
    ]
    assert [tool_call["status"] for tool_call in payload["tool_calls"]] == ["success", "failed"]
    assert payload["tool_calls"][1]["error"] == "resource_not_found"


def test_agent_prometheus_endpoint_exposes_http_and_chat_metrics() -> None:
    """The agent scrape endpoint should expose HTTP and chat outcome metrics."""
    client = _client(FakeRunnerFactory())

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )
    assert response.status_code == 200

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "text/plain" in metrics.headers["content-type"]
    body = metrics.text
    assert "agent_http_requests_total" in body
    assert 'route="/agent/chat"' in body
    assert "agent_chat_requests_total" in body
    assert 'mode="chat"' in body
    assert 'status="completed"' in body
    assert 'failure_category="none"' in body
    assert "agent_chat_duration_seconds_count" in body
    assert "agent_chat_in_progress" in body


def test_agent_chat_records_refused_and_failed_metrics() -> None:
    """Refused and failed chat outcomes should use stable metric labels."""
    refused_client = _client(FakeRunnerFactory())
    refused_response = refused_client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Synchronise les providers maintenant"}]},
    )
    assert refused_response.status_code == 200

    failed_client = _client(FailingRunnerFactory())
    failed_response = failed_client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )
    assert failed_response.status_code == 200

    body = failed_client.get("/metrics").text
    assert 'status="refused"' in body
    assert 'failure_category="read_only_refusal"' in body
    assert 'status="failed"' in body
    assert 'failure_category="llm_provider_error"' in body


def test_agent_prometheus_endpoint_can_be_disabled(monkeypatch) -> None:
    """The agent metrics route should be absent when disabled."""
    monkeypatch.setenv("AGENT_PROMETHEUS_ENABLED", "false")
    get_agent_settings.cache_clear()

    client = TestClient(
        create_app(agent_service=AgentService(_settings(), runner_factory=FakeRunnerFactory())),
    )

    assert client.get("/metrics").status_code == 404
    get_agent_settings.cache_clear()


def test_agent_prometheus_endpoint_uses_custom_path(monkeypatch) -> None:
    """The agent metrics route should honor AGENT_PROMETHEUS_PATH."""
    monkeypatch.setenv("AGENT_PROMETHEUS_PATH", "/agent-metrics")
    get_agent_settings.cache_clear()

    client = TestClient(
        create_app(agent_service=AgentService(_settings(), runner_factory=FakeRunnerFactory())),
    )

    assert client.get("/metrics").status_code == 404
    assert client.get("/agent-metrics").status_code == 200
    get_agent_settings.cache_clear()


def test_agent_no_longer_exposes_v1_chat_route() -> None:
    """The dedicated agent service should not expose a /v1 route prefix."""
    factory = FakeRunnerFactory()
    client = _client(factory)

    response = client.post(
        "/v1/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )

    assert response.status_code == 404
    assert factory.calls == 0


def test_agent_chat_refuses_write_or_execution_intent_before_llm() -> None:
    """Explicit sync/run/write requests should be refused before model execution."""
    factory = FakeRunnerFactory()
    client = _client(factory)

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Synchronise les providers maintenant"}]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "refused"
    assert "read-only" in payload["message"]
    assert payload["reflection"][0]["stage"] == "control"
    assert factory.calls == 0


def test_agent_chat_failed_response_identifies_llm_provider_errors() -> None:
    """LLM failures should be distinguishable from generic API/agent failures."""
    client = _client(FailingRunnerFactory())

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "failed"
    assert "LLM provider request failed" in payload["message"]
    assert "agent_execution_failed" in payload["warnings"]
    assert "llm_provider_error:OpenAILikeError" in payload["warnings"]


def test_agent_chat_failed_response_identifies_llm_client_cleanup_errors() -> None:
    """The common OpenAI/httpx cleanup AttributeError should point to LLM config/connectivity."""
    client = _client(ClientCleanupBugRunnerFactory())

    response = client.post(
        "/agent/chat",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "failed"
    assert "LLM client" in payload["message"]
    assert "llm_client_error:AttributeError" in payload["warnings"]


def test_agent_stream_emits_processing_reflection_tokens_and_final() -> None:
    """The SSE endpoint should expose processing, reflection, token, and final frames."""
    factory = FakeRunnerFactory()
    client = _client(factory)

    response = client.post(
        "/agent/chat/stream",
        json={"messages": [{"role": "user", "content": "Review capacity for machine 42"}]},
    )

    assert response.status_code == 200
    body = response.text
    assert "event: processing" in body
    assert "event: reflection" in body
    assert "event: tool" in body
    assert "machine_capacity_review_get" in body
    assert '"status": "success"' in body
    assert '"arguments": {"machine_id": 42, "token": "[redacted]"}' in body
    assert '"result_summary"' in body
    assert "secret-token" not in body
    assert "hidden-result-secret" not in body
    assert "event: token" in body
    assert "Capacity " in body
    assert "looks good." in body
    assert "event: final" in body

    metrics = client.get("/metrics").text
    assert 'mode="stream"' in metrics
    assert 'status="completed"' in metrics
    assert 'failure_category="none"' in metrics


def test_agent_deep_health_reports_api_connectivity(monkeypatch) -> None:
    """Deep health should make API connectivity failures explicit."""
    port = _free_tcp_port()
    monkeypatch.setenv("AGENT_API_BASE_URL", f"http://127.0.0.1:{port}")
    get_agent_settings.cache_clear()

    client = TestClient(create_app(agent_service=AgentService(_settings(), runner_factory=FakeRunnerFactory())))
    response = client.get("/health/deep")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "failed"
    assert payload["failed_checks"] == ["api"]
    assert payload["checks"]["api"]["category"] == "api_unreachable"
    assert payload["checks"]["llm"]["status"] == "skipped"


def _free_tcp_port() -> int:
    """Return an available local TCP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        return int(sock.getsockname()[1])
