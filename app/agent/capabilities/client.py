"""Read-only HTTP client used by agent capabilities."""

from datetime import date
from typing import Any, Mapping

import httpx


class ProductAPIError(RuntimeError):
    """Public downstream API error safe to return in agent envelopes."""


class AgentProductAPIClient:
    """Thin read-only JSON client over the Washing Machine API."""

    def __init__(self, base_url: str, timeout_seconds: float, authorization: str | None) -> None:
        """Store downstream API connection details for one request."""
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._authorization = authorization

    async def get_json(self, path: str, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Perform a GET request and decode a JSON object response."""
        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout_seconds) as client:
            try:
                response = await client.get(path, params=_clean_query_params(params or {}), headers=self._headers())
                response.raise_for_status()
            except httpx.TimeoutException as exc:
                raise ProductAPIError(f"product API request timed out for GET {path}") from exc
            except httpx.HTTPStatusError as exc:
                detail = _response_detail(exc.response)
                raise ProductAPIError(
                    f"product API returned {exc.response.status_code} for GET {path}: {detail}"
                ) from exc
            except httpx.HTTPError as exc:
                raise ProductAPIError(f"product API request failed for GET {path}: {exc}") from exc

        return _json_object(response, path)

    async def get_optional_json(self, path: str, params: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
        """Perform a GET request and return None for downstream 404 responses."""
        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout_seconds) as client:
            try:
                response = await client.get(path, params=_clean_query_params(params or {}), headers=self._headers())
                if response.status_code == 404:
                    return None
                response.raise_for_status()
            except httpx.TimeoutException as exc:
                raise ProductAPIError(f"product API request timed out for GET {path}") from exc
            except httpx.HTTPStatusError as exc:
                detail = _response_detail(exc.response)
                raise ProductAPIError(
                    f"product API returned {exc.response.status_code} for GET {path}: {detail}"
                ) from exc
            except httpx.HTTPError as exc:
                raise ProductAPIError(f"product API request failed for GET {path}: {exc}") from exc

        return _json_object(response, path)

    def _headers(self) -> dict[str, str]:
        """Forward only the caller Authorization header when present."""
        if not self._authorization:
            return {}
        return {"Authorization": self._authorization}


def _clean_query_params(params: Mapping[str, Any]) -> dict[str, Any]:
    """Drop null values and serialize dates for HTTP query parameters."""
    cleaned: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, date):
            cleaned[key] = value.isoformat()
        else:
            cleaned[key] = value
    return cleaned


def _json_object(response: httpx.Response, path: str) -> dict[str, Any]:
    """Decode one downstream response as a JSON object."""
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProductAPIError(f"product API returned invalid JSON for GET {path}") from exc

    if not isinstance(payload, dict):
        raise ProductAPIError(f"product API returned an unexpected payload for GET {path}")
    return payload


def _response_detail(response: httpx.Response) -> str:
    """Extract a readable error detail from a downstream response."""
    try:
        payload = response.json()
    except ValueError:
        payload = None

    if isinstance(payload, dict) and "detail" in payload:
        detail = payload["detail"]
        if isinstance(detail, list):
            return "; ".join(str(item) for item in detail)
        return str(detail)
    if response.text.strip():
        return response.text.strip()
    return response.reason_phrase
