"""LangChain runner construction."""

import logging
from typing import Any

from app.agent.config import AgentSettings
from app.agent.core.types import AgentRunner, ProgressCallback
from app.agent.langchain.prompts import REFLECTION_PROMPT, SYSTEM_PROMPT
from app.agent.capabilities import build_agent_tools


logger = logging.getLogger(__name__)


class LangChainAgentRunnerFactory:
    """Build LangChain agents connected to direct Washing Machine tools."""

    def __init__(self, settings: AgentSettings) -> None:
        """Store runtime settings."""
        self._settings = settings

    async def create(self, authorization: str | None, progress: ProgressCallback) -> AgentRunner:
        """Build one request-scoped LangChain agent."""
        from langchain.agents import create_agent
        from langchain_openai import ChatOpenAI

        await progress("Loading Washing Machine agent tools.")
        tools = build_agent_tools(self._settings, authorization)
        logger.debug(
            "agent_runner_tools_loaded tool_count=%s model=%s base_url_configured=%s authorization_present=%s",
            len(tools),
            self._settings.agent_llm_model,
            bool(self._settings.agent_llm_base_url),
            authorization is not None,
        )

        model = ChatOpenAI(**chat_model_kwargs(self._settings))
        prompt = f"{SYSTEM_PROMPT}\n\n{REFLECTION_PROMPT}"
        logger.debug(
            "agent_runner_created tool_count=%s recursion_limit=%s",
            len(tools),
            self._settings.agent_recursion_limit,
        )
        return create_agent(
            model=model,
            tools=tools,
            system_prompt=prompt,
            name="washing_machine_agent",
        )


def chat_model_kwargs(settings: AgentSettings) -> dict[str, Any]:
    """Return ChatOpenAI kwargs from settings."""
    kwargs: dict[str, Any] = {
        "model": settings.agent_llm_model,
        "temperature": settings.agent_llm_temperature,
        "timeout": settings.agent_llm_timeout_seconds,
    }
    if settings.agent_llm_api_key:
        kwargs["api_key"] = settings.agent_llm_api_key
    if settings.agent_llm_base_url:
        kwargs["base_url"] = settings.agent_llm_base_url
    return kwargs
