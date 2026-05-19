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
            yield f"The Washing Machine agent could not complete the request: {exc}"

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
                f"{self.valves.AGENT_BASE_URL.rstrip('/')}/v1/agent/chat",
                json={
                    "messages": messages,
                    "include_reflection": self.valves.INCLUDE_REFLECTION,
                },
            )
            response.raise_for_status()
            payload = response.json()

        if payload.get("status") == "failed":
            return "The Washing Machine agent could not complete the request."
        return payload.get("message") or "The Washing Machine agent returned no answer."

    async def _stream_agent(self, messages: list[dict[str, str]], __event_emitter__=None):
        emitted_answer = False
        event = None

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.valves.AGENT_BASE_URL.rstrip('/')}/v1/agent/chat/stream",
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
                    elif event == "error":
                        await self._emit_status(__event_emitter__, "Washing Machine agent failed.", done=True)
                        yield f"\n\nAgent error: {payload.get('message', 'unknown error')}"
                    elif event == "final" and not emitted_answer:
                        await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)
                        yield payload.get("message", "")
                    elif event == "final":
                        await self._emit_status(__event_emitter__, "Washing Machine agent completed.", done=True)
```

### 5. Enable and configure the Function

After saving:

1. Enable the Function with the `Active` toggle.
2. Open the Function settings/Valves.
3. Set `AGENT_BASE_URL`.
4. Keep `STREAMING=true` for the best user experience.
5. Keep `INCLUDE_REFLECTION=false` for normal users.
6. Keep `INCLUDE_PROCESSING=true` if you want OpenWebUI status updates while the agent works.

Recommended values:

| Valve | Local OpenWebUI on host | OpenWebUI in same Docker network |
| --- | --- | --- |
| `AGENT_BASE_URL` | `http://localhost:8002` | `http://agent:8002` |
| `STREAMING` | `true` | `true` |
| `INCLUDE_PROCESSING` | `true` | `true` |
| `INCLUDE_REFLECTION` | `false` | `false` |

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
| `POST /v1/agent/chat` | Non-streaming chat request |
| `POST /v1/agent/chat/stream` | Server-Sent Events streaming chat request |

Local defaults:

- Agent service from host: `http://localhost:8002`
- Agent service from another Docker container: `http://agent:8002`

The agent does not validate OIDC tokens in v1. Put authentication in OpenWebUI, a reverse proxy, or another upstream layer. If an `Authorization` header is sent to the agent, it is forwarded unchanged to the Washing Machine API.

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
  "tool_calls": [{"name": "machine_capacity_review_get"}],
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

OpenWebUI should display `message` as the assistant answer. `processing`, `reflection`, `tool_calls`, and `warnings` can be displayed in debug/status panels if useful.

## Streaming Response

`POST /v1/agent/chat/stream` returns `text/event-stream`.

| Event | OpenWebUI behavior |
| --- | --- |
| `processing` | Show a short processing status |
| `reflection` | Optional debug/audit note |
| `tool` | Optional tool-use marker |
| `token` | Append token text to the assistant message |
| `final` | Final response payload |
| `error` | Show a safe error message |

Example frames:

```text
event: processing
data: {"message":"Preparing LangChain agent."}

event: token
data: {"text":"The machine is oversized."}

event: final
data: {"status":"completed","message":"The machine is oversized.","tool_calls":[],"processing":[],"reflection":[],"warnings":[]}
```

Prefer streaming in OpenWebUI if the adapter supports SSE. Fall back to `POST /v1/agent/chat` otherwise.

## Adapter Responsibilities

The OpenWebUI adapter should:

- map OpenWebUI messages to the agent `messages` array
- keep only `user` and `assistant` messages
- call `/v1/agent/chat/stream` when streaming is enabled
- call `/v1/agent/chat` when streaming is not available
- forward `Authorization` only if OpenWebUI or an upstream layer intentionally provides one
- return only the agent answer text to normal chat users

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
            f"{AGENT_BASE_URL}/v1/agent/chat",
            json={"messages": to_agent_messages(messages), "include_reflection": False},
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()

    if payload["status"] == "failed":
        return "The Washing Machine agent could not complete the request."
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
            f"{AGENT_BASE_URL}/v1/agent/chat/stream",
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
                        yield {"type": "error", "text": payload["message"]}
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
3. Configure the OpenWebUI adapter with the agent base URL.
4. Ask: `Review capacity for machine 42`.
5. Confirm the answer uses product data and lists relevant caveats.
6. Ask: `Synchronise providers now`.
7. Confirm the agent refuses because it is read-only.
8. If streaming is enabled, confirm `processing`, `token`, and `final` events render correctly.

## Troubleshooting

| Symptom | Likely cause | Check |
| --- | --- | --- |
| OpenWebUI cannot reach the agent | Wrong network URL | Use `http://agent:8002` from Docker, `http://localhost:8002` from host |
| Agent returns failed response | LLM or API unreachable | Check agent logs and `AGENT_API_BASE_URL` |
| Product data calls fail with 401/403 | API requires auth and no valid header was forwarded | Configure auth upstream and intentional `Authorization` forwarding |
| No streaming tokens | Adapter is calling non-streaming endpoint or not parsing SSE | Use `/v1/agent/chat/stream` and handle `event:` plus `data:` lines |
| Agent refuses an action | Request asks for write/sync/run/update behavior | This is expected; the agent is read-only |

## Official OpenWebUI References

- [Functions](https://docs.openwebui.com/features/extensibility/plugin/functions/)
- [Pipe Function](https://docs.openwebui.com/features/extensibility/plugin/functions/pipe/)
- [Pipes streaming response format](https://docs.openwebui.com/features/extensibility/pipelines/pipes/)
- [Events and `__event_emitter__`](https://docs.openwebui.com/features/extensibility/plugin/development/events/)
