"""Shared typing protocols for the agent runtime."""

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any, Protocol


ProgressCallback = Callable[[str], Awaitable[None]]


class AgentRunner(Protocol):
    """Minimal protocol implemented by LangChain compiled agents."""

    async def ainvoke(self, payload: dict[str, Any], config: dict[str, Any] | None = None) -> Any:
        """Invoke the agent once."""

    def astream(
        self,
        payload: dict[str, Any],
        stream_mode: str | list[str] | None = None,
        config: dict[str, Any] | None = None,
    ) -> AsyncIterator[Any]:
        """Stream agent output."""


class AgentRunnerFactory(Protocol):
    """Factory used to build a fresh LangChain agent for one request."""

    async def create(self, authorization: str | None, progress: ProgressCallback) -> AgentRunner:
        """Return a request-scoped agent runner."""
