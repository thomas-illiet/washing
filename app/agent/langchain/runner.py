"""LangChain runner construction."""

from typing import Any

from app.agent.config import AgentSettings
from app.agent.core.types import AgentRunner, ProgressCallback
from app.agent.langchain.prompts import REFLECTION_PROMPT, SYSTEM_PROMPT
from app.agent.tools import build_agent_tools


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

        model = ChatOpenAI(**self._model_kwargs())
        prompt = f"{SYSTEM_PROMPT}\n\n{REFLECTION_PROMPT}"
        return create_agent(
            model=model,
            tools=tools,
            system_prompt=prompt,
            name="washing_machine_agent",
        )

    def _model_kwargs(self) -> dict[str, Any]:
        """Return ChatOpenAI kwargs from settings."""
        kwargs: dict[str, Any] = {
            "model": self._settings.agent_llm_model,
            "temperature": self._settings.agent_llm_temperature,
            "timeout": self._settings.agent_llm_timeout_seconds,
        }
        if self._settings.agent_llm_api_key:
            kwargs["api_key"] = self._settings.agent_llm_api_key
        if self._settings.agent_llm_base_url:
            kwargs["base_url"] = self._settings.agent_llm_base_url
        return kwargs
