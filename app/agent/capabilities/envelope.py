"""Common envelope helper for internal agent capabilities."""

from collections.abc import Awaitable, Callable
import logging
from time import perf_counter
from typing import Any

from app.agent.capabilities.client import ProductAPIError
from app.agent.capabilities.models import AgentToolEnvelope, AgentToolPagination
from internal.infra.observability import observe_agent_tool_call


logger = logging.getLogger(__name__)


class AgentToolInputError(Exception):
    """Safe tool input error that can be returned to the agent."""


async def envelope(
    success_message: str,
    load: Callable[[], Awaitable[dict[str, Any]]],
    *,
    tool_name: str,
    paginated: bool = False,
) -> dict[str, Any]:
    """Wrap a read-only product API operation in the common agent tool envelope."""
    started_at = perf_counter()
    status = "failed"
    try:
        payload = await load()
        pagination = _pagination(payload) if paginated else None
        data = {"items": payload.get("items", []), "offset": payload.get("offset", 0)} if paginated else payload
        status = "success"
        return AgentToolEnvelope(
            status="success",
            message=success_message,
            data=data,
            pagination=pagination,
            error=None,
        ).model_dump(mode="json")
    except AgentToolInputError as exc:
        logger.warning("agent_tool_failed tool_name=%s failure_category=input_error error=%s", tool_name, exc)
        return AgentToolEnvelope(
            status="failed",
            message=_failure_message(success_message),
            data={},
            pagination=None,
            error=str(exc),
        ).model_dump(mode="json")
    except ProductAPIError as exc:
        logger.warning("agent_tool_failed tool_name=%s failure_category=product_api_error error=%s", tool_name, exc)
        return AgentToolEnvelope(
            status="failed",
            message=_failure_message(success_message),
            data={},
            pagination=None,
            error=str(exc),
        ).model_dump(mode="json")
    except Exception:
        logger.exception("agent_tool_failed tool_name=%s failure_category=unexpected_error", tool_name)
        return AgentToolEnvelope(
            status="failed",
            message=_failure_message(success_message),
            data={},
            pagination=None,
            error="tool execution failed",
        ).model_dump(mode="json")
    finally:
        observe_agent_tool_call(tool_name=tool_name, status=status, duration_seconds=perf_counter() - started_at)


def _pagination(payload: dict[str, Any]) -> AgentToolPagination:
    """Build the short pagination block from an API paginated response."""
    return AgentToolPagination(
        cursor=None,
        page_size=int(payload.get("limit", 0)),
        total=int(payload.get("total", 0)),
    )


def _failure_message(success_message: str) -> str:
    """Derive the standard failed message from a short success message."""
    if success_message.endswith("ed."):
        return success_message.removesuffix("ed.") + " failed."
    return "Tool failed."
