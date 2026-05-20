"""ASGI entrypoint for the dedicated LangChain agent service."""

from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.agent.api.schemas import AgentChatRequest, AgentChatResponse
from app.agent.api.sse import sse_event
from app.agent.config import get_agent_settings
from app.agent.core.diagnostics import run_diagnostics
from app.agent.core.logging_config import configure_agent_logging
from app.agent.core.service import AgentService
from internal.infra.observability import agent_prometheus_http_middleware, configure_uvicorn_access_log_filter
from internal.infra.observability.prometheus import prometheus_response


def create_app(agent_service: AgentService | None = None) -> FastAPI:
    """Create the dedicated agent FastAPI app."""
    settings = get_agent_settings()
    configure_agent_logging(settings.agent_log_level)
    hidden_access_paths = {"/health", "/health/deep"}
    if settings.agent_prometheus_enabled:
        hidden_access_paths.add(settings.agent_prometheus_path)
    configure_uvicorn_access_log_filter(hidden_access_paths)

    app = FastAPI(
        title=settings.agent_name,
        description="Dedicated LangChain agent service for Washing Machine.",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    app.state.agent_settings = settings
    app.state.agent_service = agent_service or AgentService(settings)
    app.middleware("http")(agent_prometheus_http_middleware)

    if settings.agent_prometheus_enabled:
        app.add_api_route(settings.agent_prometheus_path, prometheus_response, methods=["GET"], include_in_schema=False)

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Public health endpoint."""
        return {"status": "ok"}

    @app.get("/health/deep")
    async def health_deep(include_llm: bool = False) -> JSONResponse:
        """Dependency diagnostics for API and optional LLM reachability."""
        report = await run_diagnostics(settings, include_llm=include_llm)
        status_code = 200 if report["status"] == "ok" else 503
        return JSONResponse(status_code=status_code, content=report)

    @app.post("/agent/chat", response_model=AgentChatResponse)
    async def chat(payload: AgentChatRequest, request: Request) -> AgentChatResponse:
        """Run one non-streaming LangChain agent turn."""
        service: AgentService = request.app.state.agent_service
        return await service.chat(payload, request)

    @app.post("/agent/chat/stream")
    async def chat_stream(payload: AgentChatRequest, request: Request) -> StreamingResponse:
        """Run one streaming LangChain agent turn as Server-Sent Events."""
        service: AgentService = request.app.state.agent_service

        async def event_source() -> AsyncIterator[str]:
            async for event in service.stream(payload, request):
                yield sse_event(event)

        return StreamingResponse(
            event_source(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return app


app = create_app()
