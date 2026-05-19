# Agent Service

The agent service is a dedicated FastAPI runtime that embeds a LangChain agent for read-only Washing Machine conversations.

It is not an OpenWebUI Pipe or Pipeline. OpenWebUI, a product UI, or any HTTP client can call it as a normal service.

## Architecture

```text
Client
  -> Agent service /v1/agent/chat or /v1/agent/chat/stream
  -> LangChain create_agent
  -> langchain-mcp-adapters MultiServerMCPClient
  -> Washing Machine MCP
  -> Washing Machine API
```

The agent does not query the database directly and does not call write/admin API routes. It uses the existing read-only MCP gateway as its business tool surface.

## Endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Public health probe. |
| `POST /v1/agent/chat` | Non-streaming chat turn returning JSON. |
| `POST /v1/agent/chat/stream` | Streaming chat turn returning Server-Sent Events. |

When OIDC is enabled, `/v1/agent/*` requires the read role. The service forwards the caller's `Authorization` header to MCP so downstream API reads keep the user's permissions.

## Request

```json
{
  "messages": [
    {"role": "user", "content": "Review capacity for machine 42"}
  ],
  "include_reflection": true
}
```

Only `user` and `assistant` messages are accepted. Server-side memory is intentionally not persisted in v1; callers send the useful conversation history on each request.

## Non-streaming Response

```json
{
  "status": "completed",
  "message": "Final assistant answer.",
  "tool_calls": [{"name": "machine_capacity_review_get"}],
  "processing": ["Received agent request.", "Loading Washing Machine MCP tools."],
  "reflection": [
    {
      "stage": "control",
      "message": "Intent accepted as read-only; MCP authorization will be forwarded when present."
    }
  ],
  "warnings": []
}
```

`reflection` is a bounded audit trail, not hidden chain-of-thought. It is designed for UI/debuggability: intent accepted/refused, final guardrail check, and important limits.

## Streaming Events

`POST /v1/agent/chat/stream` returns `text/event-stream`.

| Event | Meaning |
| --- | --- |
| `processing` | Short status text suitable for UI processing state. |
| `reflection` | Controlled audit/control note. |
| `tool` | Reserved for public tool-use notifications. |
| `token` | Assistant text fragment. |
| `final` | Final `AgentChatResponse` payload. |
| `error` | Safe error payload. |

Example frame:

```text
event: processing
data: {"message":"Preparing LangChain agent."}
```

## Control and Reflection

The service adds control around the LangChain agent:

- read-only intent preflight for explicit write/sync/execution requests
- bounded message count and message length guardrails
- controlled reflection notes for accepted/refused intent and final checks
- tool-call collection from LangChain messages when available
- safe failure responses that do not expose secrets or stack traces

The LLM still receives a strict read-only system prompt, so the service has both deterministic guardrails and model-level instructions.

## Configuration

See [Configuration](./configuration.md) for the full variable list. The key settings are:

- `AGENT_MCP_URL`
- `AGENT_LLM_MODEL`
- `AGENT_LLM_API_KEY`
- `AGENT_LLM_BASE_URL`
- `AGENT_RECURSION_LIMIT`
- `AGENT_REFLECTION_ENABLED`
- `AGENT_PROGRESS_ENABLED`

For local Docker, set `AGENT_MCP_URL=http://mcp:8001/mcp`. For a local manual run, use `AGENT_MCP_URL=http://localhost:8001/mcp`.

## Local Run

```bash
AGENT_MCP_URL=http://localhost:8001/mcp \
uv run uvicorn app.agent.main:app --reload --port 8002
```

## Validation

1. Start API and MCP.
2. Start the agent service.
3. Verify `GET http://localhost:8002/health`.
4. Call `POST /v1/agent/chat` with a read token when OIDC is enabled.
5. Ask a machine/application capacity question and confirm MCP tools are used.
6. Ask for a forbidden sync/run/update action and confirm the service refuses it.
7. Call `/v1/agent/chat/stream` and confirm `processing`, `reflection`, `token`, and `final` events are consumable by the client.
