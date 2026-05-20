"""Request-scoped context passed to agent capabilities."""

from dataclasses import dataclass

from app.agent.config import AgentSettings
from app.agent.capabilities.client import AgentProductAPIClient


@dataclass(frozen=True)
class AgentCapabilityContext:
    """Runtime context shared by one request's LangChain tools."""

    settings: AgentSettings
    authorization: str | None

    def client(self) -> AgentProductAPIClient:
        """Build a read-only product API client."""
        return AgentProductAPIClient(
            base_url=self.settings.agent_api_base_url,
            timeout_seconds=self.settings.agent_api_timeout_seconds,
            authorization=self.authorization,
        )
