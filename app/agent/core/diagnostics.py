"""Connectivity diagnostics for the agent runtime."""

from typing import Any
import re

import httpx

from app.agent.config import AgentSettings
from app.agent.langchain.runner import chat_model_kwargs


async def run_diagnostics(settings: AgentSettings, *, include_llm: bool = False) -> dict[str, Any]:
    """Check the dependencies that commonly make the agent fail."""
    checks = {
        "agent": {"status": "ok", "message": "Agent process is running."},
        "api": await _check_api(settings),
        "llm": await _check_llm(settings) if include_llm else _skipped_llm(settings),
    }
    failed = [name for name, check in checks.items() if check["status"] == "failed"]
    return {
        "status": "failed" if failed else "ok",
        "failed_checks": failed,
        "checks": checks,
    }


async def _check_api(settings: AgentSettings) -> dict[str, Any]:
    """Check API reachability from the agent container/process."""
    base_url = settings.agent_api_base_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=min(settings.agent_api_timeout_seconds, 5.0)) as client:
            response = await client.get(f"{base_url}/health")
            response.raise_for_status()
    except httpx.TimeoutException as exc:
        return _failed("api_timeout", f"Timed out calling {base_url}/health.", exc)
    except httpx.HTTPStatusError as exc:
        return _failed(
            "api_bad_status",
            f"API health returned HTTP {exc.response.status_code} at {base_url}/health.",
            exc,
        )
    except httpx.HTTPError as exc:
        return _failed("api_unreachable", f"Could not reach API at {base_url}/health.", exc)

    return {"status": "ok", "url": f"{base_url}/health", "message": "API health endpoint is reachable."}


async def _check_llm(settings: AgentSettings) -> dict[str, Any]:
    """Check LLM provider reachability with a tiny model call."""
    try:
        from langchain_core.messages import HumanMessage
        from langchain_openai import ChatOpenAI

        model = ChatOpenAI(**chat_model_kwargs(settings))
        await model.ainvoke([HumanMessage(content="Reply with exactly: ok")])
    except Exception as exc:
        return _failed(
            "llm_unreachable",
            "LLM diagnostic call failed. Check model, base URL, API key, quota, and network access.",
            exc,
        )

    return {
        "status": "ok",
        "model": settings.agent_llm_model,
        "base_url_configured": bool(settings.agent_llm_base_url),
        "message": "LLM provider answered a diagnostic call.",
    }


def _skipped_llm(settings: AgentSettings) -> dict[str, Any]:
    """Return the skipped LLM diagnostic state."""
    return {
        "status": "skipped",
        "model": settings.agent_llm_model,
        "base_url_configured": bool(settings.agent_llm_base_url),
        "message": "Pass include_llm=true to run a live LLM diagnostic call.",
    }


def _failed(category: str, message: str, exc: Exception) -> dict[str, Any]:
    """Build a safe failed diagnostic payload."""
    return {
        "status": "failed",
        "category": category,
        "message": message,
        "error_type": exc.__class__.__name__,
        "error": _safe_error(str(exc)),
    }


def _safe_error(value: str) -> str:
    """Redact obvious secret-like values from diagnostic errors."""
    cleaned = value.replace("\n", " ").strip()
    cleaned = re.sub(r"sk-[A-Za-z0-9_-]+", "sk-***", cleaned)
    cleaned = re.sub(r"Bearer\s+[A-Za-z0-9._~+/=-]+", "Bearer ***", cleaned, flags=re.IGNORECASE)
    return cleaned[:500]
