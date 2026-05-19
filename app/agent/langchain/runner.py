"""LangChain runner construction."""

from typing import Any

from app.agent.config import AgentSettings
from app.agent.core.types import AgentRunner, ProgressCallback
from app.agent.langchain.prompts import REFLECTION_PROMPT, SYSTEM_PROMPT


class LangChainAgentRunnerFactory:
    """Build LangChain agents connected to the Washing Machine MCP gateway."""

    def __init__(self, settings: AgentSettings) -> None:
        """Store runtime settings."""
        self._settings = settings

    async def create(self, authorization: str | None, progress: ProgressCallback) -> AgentRunner:
        """Build one request-scoped LangChain agent."""
        from langchain.agents import create_agent
        from langchain_mcp_adapters.client import MultiServerMCPClient
        from langchain_openai import ChatOpenAI

        client = MultiServerMCPClient({"washing_machine": self._mcp_client_config(authorization)})
        await progress("Loading Washing Machine MCP tools.")
        tools = await client.get_tools()

        model = ChatOpenAI(**self._model_kwargs())
        prompt = f"{SYSTEM_PROMPT}\n\n{REFLECTION_PROMPT}"
        return create_agent(
            model=model,
            tools=tools,
            system_prompt=prompt,
            name="washing_machine_agent",
        )

    def _mcp_client_config(self, authorization: str | None) -> dict[str, Any]:
        """Return the MCP client config for one request."""
        config: dict[str, Any] = {
            "url": self._settings.agent_mcp_url,
            "transport": "streamable_http",
        }
        if authorization:
            config["headers"] = {"Authorization": authorization}
        return config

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
