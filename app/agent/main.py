"""ASGI entrypoint for the dedicated LangChain agent service."""

from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.agent.api.schemas import AgentChatRequest, AgentChatResponse
from app.agent.api.sse import sse_event
from app.agent.config import get_agent_settings
from app.agent.core.service import AgentService
from internal.infra.auth import OIDCAuthenticationError, authorize_request
from internal.infra.observability import configure_uvicorn_access_log_filter

API_V1_PREFIX = "/v1"


def create_app(agent_service: AgentService | None = None) -> FastAPI:
    """Create the dedicated agent FastAPI app."""
    configure_uvicorn_access_log_filter({"/health"})
    settings = get_agent_settings()
    app = FastAPI(
        title=settings.agent_name,
        description="Dedicated LangChain agent service for Washing Machine.",
        docs_url=None,
        redoc_url=None,
        openapi_url=f"{API_V1_PREFIX}/openapi.json",
    )
    app.state.agent_service = agent_service or AgentService(settings)

    @app.middleware("http")
    async def oidc_http_middleware(request: Request, call_next):
        """Protect agent requests with read-role OIDC authorization."""
        if request.url.path.startswith(f"{API_V1_PREFIX}/agent"):
            try:
                await authorize_request(request, required_role="user")
            except OIDCAuthenticationError as exc:
                headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
                return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)
        return await call_next(request)

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Public health endpoint."""
        return {"status": "ok"}

    @app.post(f"{API_V1_PREFIX}/agent/chat", response_model=AgentChatResponse)
    async def chat(payload: AgentChatRequest, request: Request) -> AgentChatResponse:
        """Run one non-streaming LangChain agent turn."""
        service: AgentService = request.app.state.agent_service
        return await service.chat(payload, request)

    @app.post(f"{API_V1_PREFIX}/agent/chat/stream")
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
