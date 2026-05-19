"""Safe public error classification for agent failures."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentExecutionFailure:
    """Safe failure details exposed through the agent API."""

    category: str
    message: str
    warning: str


def classify_agent_execution_error(exc: Exception) -> AgentExecutionFailure:
    """Map an internal exception to a safe public failure category."""
    module = exc.__class__.__module__
    name = exc.__class__.__name__

    if _looks_like_openai_cleanup_bug(exc):
        return AgentExecutionFailure(
            category="llm_client_error",
            message=(
                "The agent failed while preparing or cleaning up the LLM client. "
                "Check AGENT_LLM_MODEL, AGENT_LLM_BASE_URL, AGENT_LLM_API_KEY, and LLM provider connectivity."
            ),
            warning=f"llm_client_error:{name}",
        )

    if module.startswith(("openai", "langchain_openai")):
        return AgentExecutionFailure(
            category="llm_provider_error",
            message=f"The LLM provider request failed ({name}). Check LLM credentials, model, base URL, and network access.",
            warning=f"llm_provider_error:{name}",
        )

    if module.startswith("httpx"):
        return AgentExecutionFailure(
            category="network_error",
            message=f"A downstream network request failed ({name}). Check agent network access, LLM base URL, and API base URL.",
            warning=f"network_error:{name}",
        )

    return AgentExecutionFailure(
        category="agent_runtime_error",
        message=f"The agent runtime failed ({name}). Check agent logs for the full traceback.",
        warning=f"agent_runtime_error:{name}",
    )


def _looks_like_openai_cleanup_bug(exc: Exception) -> bool:
    text = f"{exc.__class__.__name__}: {exc}".lower()
    return "_state" in text and ("httpxclient" in text or "wrapper" in text or "openai" in text)
