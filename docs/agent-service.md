# Agent Service

The agent service is a dedicated FastAPI runtime that embeds a LangChain agent for read-only Washing Machine conversations.

It is not an OpenWebUI Pipe or Pipeline. OpenWebUI, a product UI, or any HTTP client can call it as a normal service.

## Architecture

```text
Client
  -> Agent service /agent/chat or /agent/chat/stream
  -> LangChain create_agent
  -> Agent-owned StructuredTool registry
  -> Washing Machine API
```

The agent does not query the database directly and does not call write/admin API routes. It owns a read-only LangChain tool registry under `app/agent/capabilities` and every product data lookup goes through the HTTP API.

Tools are grouped by category in the registry and exposed to LangChain with category metadata/tags:

| Category | Purpose |
| --- | --- |
| `metadata` | Product/version utility reads |
| `platforms` | Platform listing, detail, prices, and summary reads |
| `math` | Deterministic arithmetic, conversion, ratio, and basic statistics calculations |
| `applications.catalog` | Application search, detail, dimensions, and machine membership reads |
| `applications.capacity` | Application stats, capacity review, and reclaimable capacity reads |
| `applications.optimizations` | Application optimization listing and summary reads |
| `machines.inventory` | Machine listing, search, identity, and detail reads |
| `machines.capacity` | Machine current capacity, summaries, environment ratios, reclaimable capacity, and review reads |
| `machines.flavors` | Machine flavor history, global flavor changes, and timeline reads |
| `machines.metrics` | Machine metric list, averages, freshness, history, summary, and latest metric reads |
| `machines.optimizations` | Machine optimization listing and detail reads |
| `machines.providers` | Machine metric provider listing, detail, visibility, and attachment reads |
| `machines.provisioners` | Machine inventory provisioner listing, detail, machine, and provider attachment reads |

## Endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Public health probe. |
| `GET /health/deep` | Dependency diagnostics for agent -> API, with optional live LLM check via `include_llm=true`. |
| `POST /agent/chat` | Non-streaming chat turn returning JSON. |
| `POST /agent/chat/stream` | Streaming chat turn returning Server-Sent Events. |

The agent service does not validate OIDC tokens in v1. Keep authentication at the API gateway, reverse proxy, OpenWebUI, or another upstream layer for now. If the caller sends an `Authorization` header, the agent forwards it unchanged to the API so downstream reads can keep the caller context.

`GET /health/deep` is intended for debugging deployment issues. Without query parameters it checks the agent process and API reachability. With `include_llm=true`, it also performs a small live LLM request, so use it only when you want to verify provider credentials/network access.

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
  "tool_calls": [
    {
      "id": "call_capacity_1",
      "name": "machine_capacity_review_get",
      "category": "machines",
      "category_path": "machines.capacity",
      "arguments": {"machine_id": 42},
      "status": "success",
      "message": "Machine capacity review loaded.",
      "result_summary": {
        "data": {
          "keys": ["machine_id", "hostname"],
          "sample": {"machine_id": 42, "hostname": "vm-42"}
        }
      },
      "error": null
    }
  ],
  "processing": ["Received agent request.", "Loading Washing Machine agent tools."],
  "reflection": [
    {
      "stage": "control",
      "message": "Intent accepted as read-only; caller Authorization header will be forwarded when present."
    }
  ],
  "warnings": []
}
```

`reflection` is a bounded audit trail, not hidden chain-of-thought. It is designed for UI/debuggability: intent accepted/refused, final guardrail check, and important limits.

## Streaming Events

`POST /agent/chat/stream` returns `text/event-stream`.

| Event | Meaning |
| --- | --- |
| `processing` | Short status text suitable for UI processing state. |
| `reflection` | Controlled audit/control note. |
| `tool` | Public tool-use notification with sanitized arguments and result summary. |
| `token` | Assistant text fragment. |
| `final` | Final `AgentChatResponse` payload. |
| `error` | Safe error payload. |

Example frame:

```text
event: processing
data: {"message":"Preparing LangChain agent."}

event: tool
data: {"id":"call_capacity_1","name":"machine_capacity_review_get","arguments":{"machine_id":42},"status":"success","result_summary":{"data":{"sample":{"machine_id":42,"hostname":"vm-42"}}}}
```

## Control and Reflection

The service adds control around the LangChain agent:

- read-only intent preflight for explicit write/sync/execution requests
- bounded message count and message length guardrails
- controlled reflection notes for accepted/refused intent and final checks
- ordered tool-call collection from LangChain messages, including duplicate tool names when called more than once
- agent-owned read-only tools with stable `status/message/data/pagination/error` envelopes
- safe failure responses that do not expose secrets or stack traces
- explicit failure warning prefixes such as `llm_client_error:*`, `llm_provider_error:*`, `network_error:*`, and `agent_runtime_error:*`

The LLM still receives a strict read-only system prompt, so the service has both deterministic guardrails and model-level instructions.

## Configuration

See [Configuration](./configuration.md) for the full variable list. The key settings are:

- `AGENT_API_BASE_URL`
- `AGENT_API_TIMEOUT_SECONDS`
- `AGENT_LLM_MODEL`
- `AGENT_LLM_API_KEY`
- `AGENT_LLM_BASE_URL`
- `AGENT_RECURSION_LIMIT`
- `AGENT_REFLECTION_ENABLED`
- `AGENT_PROGRESS_ENABLED`
- `AGENT_LOG_LEVEL`
- `AGENT_PROMETHEUS_ENABLED`
- `AGENT_PROMETHEUS_PATH`

For local Docker, set `AGENT_API_BASE_URL=http://api:8000`. For a local manual run, use `AGENT_API_BASE_URL=http://localhost:8000`.

## Local Run

```bash
AGENT_API_BASE_URL=http://localhost:8000 \
uv run uvicorn app.agent.main:app --reload --port 8002
```

## Validation

1. Start the API.
2. Start the agent service.
3. Verify `GET http://localhost:8002/health`.
4. Verify `GET http://localhost:8002/health/deep`.
5. Optional: verify `GET http://localhost:8002/health/deep?include_llm=true`.
6. Verify `GET http://localhost:8002/metrics`.
7. Call `POST /agent/chat`.
8. Ask a machine/application capacity question and confirm agent tools are used.
9. Ask for a forbidden sync/run/update action and confirm the service refuses it.
10. Call `/agent/chat/stream` and confirm `processing`, `reflection`, `token`, and `final` events are consumable by the client.
