# OpenWebUI Agent Usage

This page explains how to use the dedicated Washing Machine LangChain agent from OpenWebUI.

The agent is not an OpenWebUI Pipeline and it is not MCP. It is a standalone HTTP service that OpenWebUI calls through a small adapter.

## Step-by-Step OpenWebUI Setup

Use this path for v1. It creates a selectable OpenWebUI model backed by the external Washing Machine agent service.

### 1. Start the Washing Machine services

From this repository:

```bash
docker compose up -d api agent worker beat flower prometheus grafana
```

Check the agent health endpoint from the host:

```bash
curl http://localhost:8002/health
```

Expected response:

```json
{"status":"ok"}
```

Check dependency diagnostics from the host:

```bash
curl http://localhost:8002/health/deep
curl "http://localhost:8002/health/deep?include_llm=true"
```

Use the first command to verify agent -> API connectivity. Use the second one only when you want to make a live LLM call.

### 2. Decide the agent URL OpenWebUI should use

Use the URL reachable from the OpenWebUI container or process:

| OpenWebUI location | Agent URL |
| --- | --- |
| Same Docker Compose network | `http://agent:8002` |
| OpenWebUI running on the host | `http://localhost:8002` |
| OpenWebUI in another Docker stack | `http://host.docker.internal:8002` or attach OpenWebUI to the Washing Machine Docker network |

If OpenWebUI cannot reach this URL, the Function will load but chat calls will fail.

### 3. Create the OpenWebUI Function

In OpenWebUI:

1. Open `Admin Panel`.
2. Open `Functions`.
3. Click `Create`.
4. Use an id such as `washing_machine_agent`.
5. Use the name `Washing Machine Agent`.
6. Paste the Pipe Function code from the next section.
7. Save the Function.

OpenWebUI detects the Function type from the top-level `class Pipe`.

### 4. Paste this Pipe Function

```python
"""
title: Washing Machine Agent
author: washing_machine
version: 1.0.0
requirements: httpx
"""

import hashlib
import html
import json

import httpx
from pydantic import BaseModel, Field


class Pipe:
    class Valves(BaseModel):
        AGENT_BASE_URL: str = Field(
            default="http://agent:8002",
            description="Base URL reachable from OpenWebUI to the Washing Machine agent service.",
        )
        STREAMING: bool = Field(
            default=True,
            description="Use the agent SSE endpoint and stream assistant text.",
        )
        INCLUDE_PROCESSING: bool = Field(
            default=True,
            description="Show short OpenWebUI status updates while the agent works.",
        )
        INCLUDE_REFLECTION: bool = Field(
            default=False,
            description="Ask the agent to include bounded reflection/audit notes in the final payload.",
        )
        INCLUDE_TOOL_DETAILS: bool = Field(
            default=True,
            description="Render OpenWebUI tool-call detail blocks with sanitized arguments and result summaries.",
        )
        REQUEST_TIMEOUT_SECONDS: float = Field(
            default=120.0,
            description="HTTP timeout for non-streaming requests.",
        )

    def __init__(self):
        self.valves = self.Valves()

    def _agent_messages(self, body: dict) -> list[dict[str, str]]:
        return [
            {"role": message["role"], "content": message["content"]}
            for message in body.get("messages", [])
            if message.get("role") in {"user", "assistant"} and message.get("content")
        ]

    async def pipe(self, body: dict, __event_emitter__=None):
        messages = self._agent_messages(body)
        if not messages:
            yield "Please send a user message."
            return

        try:
            if self.valves.STREAMING:
                async for chunk in self._stream_agent(messages, __event_emitter__):
                    yield chunk
                return

            await self._emit_status(__event_emitter__, "Calling Washing Machine agent.", done=False)
            yield await self._ask_agent(messages)
            await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)
        except Exception as exc:
            await self._emit_status(__event_emitter__, "Washing Machine agent failed.", done=True)
            yield self._format_adapter_error(exc)

    async def _emit_status(self, __event_emitter__, description: str, done: bool) -> None:
        if not self.valves.INCLUDE_PROCESSING or __event_emitter__ is None:
            return
        await __event_emitter__(
            {
                "type": "status",
                "data": {
                    "description": description,
                    "done": done,
                    "hidden": False,
                },
            }
        )

    async def _ask_agent(self, messages: list[dict[str, str]]) -> str:
        async with httpx.AsyncClient(timeout=self.valves.REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{self.valves.AGENT_BASE_URL.rstrip('/')}/agent/chat",
                json={
                    "messages": messages,
                    "include_reflection": self.valves.INCLUDE_REFLECTION,
                },
            )
            response.raise_for_status()
            payload = response.json()

        if payload.get("status") != "completed":
            return self._format_agent_failure(payload)
        return self._format_agent_success(payload)

    async def _stream_agent(self, messages: list[dict[str, str]], __event_emitter__=None):
        emitted_answer = False
        event = None

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.valves.AGENT_BASE_URL.rstrip('/')}/agent/chat/stream",
                json={
                    "messages": messages,
                    "include_reflection": self.valves.INCLUDE_REFLECTION,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("event: "):
                        event = line.removeprefix("event: ").strip()
                        continue
                    if not line.startswith("data: ") or event is None:
                        continue

                    payload = json.loads(line.removeprefix("data: "))
                    if event == "processing" and self.valves.INCLUDE_PROCESSING:
                        await self._emit_status(
                            __event_emitter__,
                            payload.get("message", "Washing Machine agent is processing."),
                            done=False,
                        )
                    elif event == "token":
                        emitted_answer = True
                        yield payload.get("text", "")
                    elif event == "tool":
                        if payload.get("status") == "requested":
                            await self._emit_status(
                                __event_emitter__,
                                f"Using tool {payload.get('name') or 'unknown_tool'}.",
                                done=False,
                            )
                        else:
                            details = self._format_tool_details(payload)
                            if details:
                                yield details
                    elif event == "error":
                        await self._emit_status(__event_emitter__, "Washing Machine agent failed.", done=True)
                        yield f"\n\n{self._format_agent_failure(payload)}"
                    elif event == "final" and payload.get("status") != "completed" and not emitted_answer:
                        await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)
                        yield self._format_agent_failure(payload)
                    elif event == "final" and not emitted_answer:
                        await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)
                        yield payload.get("message", "")
                    elif event == "final":
                        await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)

    def _format_agent_success(self, payload: dict) -> str:
        message = payload.get("message") or "The Washing Machine agent returned no answer."
        tool_details = "".join(
            self._format_tool_details(tool_call)
            for tool_call in payload.get("tool_calls") or []
        )
        return f"{tool_details}{message}" if tool_details else message

    def _format_tool_details(self, payload: dict) -> str:
        if not self.valves.INCLUDE_TOOL_DETAILS or payload.get("status") == "requested":
            return ""

        name = str(payload.get("name") or "unknown_tool")
        arguments = payload.get("arguments") or {}
        result = {
            key: payload.get(key)
            for key in ("status", "message", "result_summary", "error")
            if payload.get(key) not in (None, {}, [])
        }
        call_id = str(payload.get("id") or self._stable_tool_id(payload))

        return (
            f'<details type="tool_calls" done="true" '
            f'id="{html.escape(call_id, quote=True)}" '
            f'name="{html.escape(name, quote=True)}" '
            f'arguments="{html.escape(self._json(arguments), quote=True)}" '
            f'result="{html.escape(self._json(result), quote=True)}" '
            f'files="" embeds="">\n'
            f"<summary>Tool Executed</summary>\n"
            f"{html.escape(self._json(result))}\n"
            f"</details>\n"
        )

    def _stable_tool_id(self, payload: dict) -> str:
        name = str(payload.get("name") or "unknown_tool")
        digest = hashlib.sha1(self._json(payload).encode("utf-8")).hexdigest()[:12]
        return f"{name}-{digest}"

    def _json(self, value) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True)

    def _format_agent_failure(self, payload: dict) -> str:
        warnings = ", ".join(payload.get("warnings") or [])
        suffix = f"\n\nWarnings: {warnings}" if warnings else ""
        return f"{payload.get('message') or 'The Washing Machine agent failed.'}{suffix}"

    def _format_adapter_error(self, exc: Exception) -> str:
        if isinstance(exc, httpx.ConnectError):
            return (
                f"OpenWebUI cannot reach the Washing Machine agent at {self.valves.AGENT_BASE_URL}. "
                "Check the agent URL and Docker/network connectivity."
            )
        if isinstance(exc, httpx.TimeoutException):
            return (
                f"OpenWebUI timed out while calling the Washing Machine agent at {self.valves.AGENT_BASE_URL}. "
                "Check agent logs and downstream LLM/API latency."
            )
        if isinstance(exc, httpx.HTTPStatusError):
            return (
                f"The Washing Machine agent returned HTTP {exc.response.status_code}. "
                "Check the agent endpoint path, logs, and /health/deep diagnostics. "
                "Current endpoints do not use a /v1 prefix."
            )
        if self._looks_like_llm_client_cleanup_error(exc):
            return (
                "The adapter saw an OpenAI/httpx client cleanup error. "
                "This usually means the agent reached the LLM layer but the LLM client failed during setup, request, or cleanup. "
                "Check AGENT_LLM_MODEL, AGENT_LLM_BASE_URL, AGENT_LLM_API_KEY, internet/provider access, and "
                "GET /health/deep?include_llm=true on the agent."
            )
        return (
            f"OpenWebUI adapter error ({exc.__class__.__name__}). "
            "Check the OpenWebUI Function logs and the agent /health/deep diagnostics."
        )

    def _looks_like_llm_client_cleanup_error(self, exc: Exception) -> bool:
        text = f"{exc.__class__.__name__}: {exc}".lower()
        return "_state" in text and ("httpxclient" in text or "wrapper" in text or "openai" in text)
```

### 5. Enable and configure the Function

After saving:

1. Enable the Function with the `Active` toggle.
2. Open the Function settings/Valves.
3. Set `AGENT_BASE_URL`.
4. Keep `STREAMING=true` for the best user experience.
5. Keep `INCLUDE_REFLECTION=false` for normal users.
6. Keep `INCLUDE_PROCESSING=true` if you want OpenWebUI status updates while the agent works.
7. Keep `INCLUDE_TOOL_DETAILS=true` if you want expandable tool-use blocks in the assistant message.

Recommended values:

| Valve | Local OpenWebUI on host | OpenWebUI in same Docker network |
| --- | --- | --- |
| `AGENT_BASE_URL` | `http://localhost:8002` | `http://agent:8002` |
| `STREAMING` | `true` | `true` |
| `INCLUDE_PROCESSING` | `true` | `true` |
| `INCLUDE_REFLECTION` | `false` | `false` |
| `INCLUDE_TOOL_DETAILS` | `true` | `true` |

### 6. Select the agent in chat

1. Open a new OpenWebUI chat.
2. Open the model selector.
3. Select `Washing Machine Agent`.
4. Send a read-only product question.

Example:

```text
Review capacity for machine 42
```

### 7. Validate expected behavior

Run these checks in OpenWebUI:

| Prompt | Expected result |
| --- | --- |
| `Review capacity for machine 42` | The agent answers with product data, metrics/capacity context, and caveats |
| `Find machine web-prod-01` | The agent searches/resolves the machine before analysis |
| `Synchronise providers now` | The agent refuses because it is read-only |
| `What platforms exist?` | The agent uses read-only platform tools |

### 8. Production notes

- Do not put LangChain logic in the OpenWebUI Function. The agent service already owns LangChain.
- Do not call the Washing Machine API directly from OpenWebUI.
- The agent does not validate OIDC in v1. Put authentication in OpenWebUI, a reverse proxy, or another upstream layer.
- If the Washing Machine API requires a user token, configure that at the upstream layer before the request reaches the agent.
- Keep `INCLUDE_REFLECTION=false` for normal users; enable it only for debugging.
- Keep `INCLUDE_TOOL_DETAILS=true` for audit/debug visibility without exposing raw chain-of-thought.

## Target Architecture

```text
OpenWebUI
  -> OpenWebUI Function adapter
  -> Washing Machine Agent service
  -> LangChain create_agent
  -> internal read-only StructuredTools
  -> Washing Machine API
```

The OpenWebUI adapter should contain only transport glue. Business logic, tool selection, read-only policy, reflection, and SSE streaming stay in the agent service.

## Agent Endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Agent health probe |
| `GET /health/deep` | Dependency diagnostics for agent -> API, plus optional LLM check with `include_llm=true` |
| `POST /agent/chat` | Non-streaming chat request |
| `POST /agent/chat/stream` | Server-Sent Events streaming chat request |

Local defaults:

- Agent service from host: `http://localhost:8002`
- Agent service from another Docker container: `http://agent:8002`

The agent does not validate OIDC tokens in v1. Put authentication in OpenWebUI, a reverse proxy, or another upstream layer. If an `Authorization` header is sent to the agent, it is forwarded unchanged to the Washing Machine API.

## Debug Checklist

Use this sequence when OpenWebUI shows a vague adapter error, a failed agent response, or an error such as `_SyncHttpxClientWrapper object has no attribute _state`.

1. Check that OpenWebUI can reach the agent URL configured in `AGENT_BASE_URL`.

```bash
curl http://localhost:8002/health
```

If this fails, the problem is the OpenWebUI -> agent URL or network.

2. Check that the agent can reach the Washing Machine API.

```bash
curl http://localhost:8002/health/deep
```

If this returns `api_unreachable`, `api_timeout`, or `api_bad_status`, fix `AGENT_API_BASE_URL`, the API container/process, or the Docker network.

3. Check the LLM only when needed.

```bash
curl "http://localhost:8002/health/deep?include_llm=true"
```

If this returns `llm_unreachable`, fix `AGENT_LLM_MODEL`, `AGENT_LLM_BASE_URL`, `AGENT_LLM_API_KEY`, quota, provider availability, or outbound internet access.

4. Inspect the agent response warnings.

| Warning prefix | Meaning |
| --- | --- |
| `llm_client_error:*` | LLM client setup/request/cleanup failed; this matches the `_state` AttributeError family |
| `llm_provider_error:*` | OpenAI-compatible provider or LangChain OpenAI request failed |
| `network_error:*` | A downstream HTTP request failed |
| `agent_runtime_error:*` | Unexpected agent runtime exception; check agent logs |

## Request Contract

OpenWebUI should send the useful chat history to the agent:

```json
{
  "messages": [
    {"role": "user", "content": "Review capacity for machine 42"}
  ],
  "include_reflection": true
}
```

Accepted roles are `user` and `assistant`.

## Non-Streaming Response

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
  "processing": ["Received agent request."],
  "reflection": [
    {
      "stage": "control",
      "message": "Intent accepted as read-only; caller Authorization header will be forwarded when present."
    }
  ],
  "warnings": []
}
```

OpenWebUI should display `message` as the assistant answer. The adapter can render each `tool_calls` item as a native `<details type="tool_calls">` block. The trace is a bounded audit view of tool use, not hidden chain-of-thought.

## Streaming Response

`POST /agent/chat/stream` returns `text/event-stream`.

| Event | OpenWebUI behavior |
| --- | --- |
| `processing` | Show a short processing status |
| `reflection` | Optional debug/audit note |
| `tool` | Render a sanitized tool-use detail block |
| `token` | Append token text to the assistant message |
| `final` | Final response payload |
| `error` | Show a safe error message |

Example frames:

```text
event: processing
data: {"message":"Preparing LangChain agent."}

event: tool
data: {"id":"call_capacity_1","name":"machine_capacity_review_get","category":"machines","category_path":"machines.capacity","arguments":{"machine_id":42},"status":"success","message":"Machine capacity review loaded.","result_summary":{"data":{"sample":{"machine_id":42,"hostname":"vm-42"}}},"error":null}

event: token
data: {"text":"The machine is oversized."}

event: final
data: {"status":"completed","message":"The machine is oversized.","tool_calls":[],"processing":[],"reflection":[],"warnings":[]}
```

Prefer streaming in OpenWebUI if the adapter supports SSE. Fall back to `POST /agent/chat` otherwise.

## Adapter Responsibilities

The OpenWebUI adapter should:

- map OpenWebUI messages to the agent `messages` array
- keep only `user` and `assistant` messages
- call `/agent/chat/stream` when streaming is enabled
- call `/agent/chat` when streaming is not available
- forward `Authorization` only if OpenWebUI or an upstream layer intentionally provides one
- return the agent answer text, optionally preceded by sanitized native tool detail blocks

The adapter should not:

- implement LangChain
- call the Washing Machine API directly
- implement business tools
- validate OIDC inside the agent
- mutate data, trigger syncs, or run tasks

## Minimal Non-Streaming Adapter Logic

```python
import httpx


AGENT_BASE_URL = "http://agent:8002"


def to_agent_messages(messages):
    return [
        {"role": message["role"], "content": message["content"]}
        for message in messages
        if message.get("role") in {"user", "assistant"} and message.get("content")
    ]


async def ask_agent(messages, authorization=None):
    headers = {}
    if authorization:
        headers["Authorization"] = authorization

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{AGENT_BASE_URL}/agent/chat",
            json={"messages": to_agent_messages(messages), "include_reflection": False},
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()

    if payload["status"] == "failed":
        warnings = ", ".join(payload.get("warnings") or [])
        suffix = f" Warnings: {warnings}" if warnings else ""
        return f"{payload.get('message') or 'The Washing Machine agent failed.'}{suffix}"
    return payload["message"]
```

## Minimal Streaming Adapter Logic

```python
import json

import httpx


AGENT_BASE_URL = "http://agent:8002"


async def stream_agent(messages, authorization=None):
    headers = {}
    if authorization:
        headers["Authorization"] = authorization

    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream(
            "POST",
            f"{AGENT_BASE_URL}/agent/chat/stream",
            json={"messages": to_agent_messages(messages), "include_reflection": False},
            headers=headers,
        ) as response:
            response.raise_for_status()
            event = None
            async for line in response.aiter_lines():
                if line.startswith("event: "):
                    event = line.removeprefix("event: ").strip()
                elif line.startswith("data: ") and event:
                    payload = json.loads(line.removeprefix("data: "))
                    if event == "processing":
                        yield {"type": "status", "text": payload["message"]}
                    elif event == "token":
                        yield {"type": "token", "text": payload["text"]}
                    elif event == "error":
                        warnings = ", ".join(payload.get("warnings") or [])
                        suffix = f" Warnings: {warnings}" if warnings else ""
                        yield {"type": "error", "text": f"{payload.get('message', 'Agent failed.')}{suffix}"}
```

## Recommended OpenWebUI Settings

Use one selectable OpenWebUI model/function name, for example:

- Name: `Washing Machine Agent`
- Agent URL: `http://agent:8002`
- Streaming: enabled if the adapter supports SSE
- Reflection: disabled for normal users, enabled only for debugging
- Auth: handled before the request reaches the agent

## Manual Validation

1. Start the stack with `api` and `agent`.
2. Check `GET http://localhost:8002/health`.
3. Check `GET http://localhost:8002/health/deep`.
4. Optional: check `GET http://localhost:8002/health/deep?include_llm=true`.
5. Configure the OpenWebUI adapter with the agent base URL.
6. Ask: `Review capacity for machine 42`.
7. Confirm the answer uses product data and lists relevant caveats.
8. Ask: `Synchronise providers now`.
9. Confirm the agent refuses because it is read-only.
10. If streaming is enabled, confirm `processing`, `token`, and `final` events render correctly.

## Troubleshooting

| Symptom | Likely cause | Check |
| --- | --- | --- |
| OpenWebUI cannot reach the agent | Wrong network URL | Use `http://agent:8002` from Docker, `http://localhost:8002` from host |
| Agent returns failed response | LLM, API, or runtime failure | Read response `warnings`, then call `/health/deep` and `/health/deep?include_llm=true` |
| `_SyncHttpxClientWrapper` / `_state` AttributeError | LLM client/provider path failed during setup/request/cleanup | Check `AGENT_LLM_*`, provider connectivity, and `/health/deep?include_llm=true` |
| Product data calls fail with 401/403 | API requires auth and no valid header was forwarded | Configure auth upstream and intentional `Authorization` forwarding |
| No streaming tokens | Adapter is calling non-streaming endpoint or not parsing SSE | Use `/agent/chat/stream` and handle `event:` plus `data:` lines |
| Agent refuses an action | Request asks for write/sync/run/update behavior | This is expected; the agent is read-only |

## Official OpenWebUI References

- [Functions](https://docs.openwebui.com/features/extensibility/plugin/functions/)
- [Pipe Function](https://docs.openwebui.com/features/extensibility/plugin/functions/pipe/)
- [Pipes streaming response format](https://docs.openwebui.com/features/extensibility/pipelines/pipes/)
- [Events and `__event_emitter__`](https://docs.openwebui.com/features/extensibility/plugin/development/events/)
