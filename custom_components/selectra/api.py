"""API client for the Selectra Planning API."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import aiohttp

from .const import API_BASE_URL


def normalize_details(details: dict[str, Any]) -> dict[str, Any]:
    """Give a /planning/details payload the legacy keys the integration reads.

    FR, CH and DE still answer in the legacy shape. Every other country
    answers in the v2 envelope, where the features live under
    `supply.features`, the provider under `offer.provider` and the
    distributor under `network`. Read as legacy, a v2 offer had no
    features, so the period step showed no choices and could not be
    submitted. Keys already present are left alone, so this is idempotent.
    """
    supply = details.get("supply")
    if "features" not in details and isinstance(supply, dict):
        details["features"] = supply.get("features") or []

    offer = details.get("offer")
    provider = offer.get("provider") if isinstance(offer, dict) else None
    if isinstance(provider, dict):
        offer.setdefault("provider_name", provider.get("name"))
        offer.setdefault("logo", provider.get("logo"))

    if "distributor" not in details and isinstance(details.get("network"), dict):
        details["distributor"] = details["network"]

    return details


def _parse_retry_after(header_value: str | None) -> int | None:
    """Parse an HTTP Retry-After header.

    Per RFC 9110 the value can be either a non-negative integer (seconds)
    or an HTTP-date. Returns the delay in seconds, or None if unparseable.
    """
    if not header_value:
        return None

    value = header_value.strip()
    if value.isdigit():
        return int(value)

    try:
        retry_at = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if retry_at is None:
        return None

    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)

    delta = (retry_at - datetime.now(timezone.utc)).total_seconds()
    return max(0, int(delta))


class SelectraApiError(Exception):
    """Base exception for Selectra API errors."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class SelectraAuthError(SelectraApiError):
    """Authentication error (401/403)."""


class SelectraRequalificationError(SelectraApiError):
    """Raised when the API indicates requalification is needed."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class SelectraRateLimitError(SelectraApiError):
    """Raised when the API returns 429 Too Many Requests."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message, status=status)
        self.retry_after = retry_after


class SelectraServerError(SelectraApiError):
    """Raised when the API returns a 5xx server error."""


class SelectraApiClient:
    """Client for the Selectra Planning API."""

    def __init__(self, token: str, session: aiohttp.ClientSession) -> None:
        self._token = token
        self._session = session
        self._base_url = API_BASE_URL

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        json_data: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
    ) -> Any:
        """Make an API request."""
        url = f"{self._base_url}{path}"
        try:
            async with self._session.request(
                method, url, json=json_data, params=params, headers=self._headers
            ) as resp:
                if resp.status in (401, 403):
                    raise SelectraAuthError(
                        "Authentication failed. Check your API token.",
                        status=resp.status,
                    )
                if resp.status == 429:
                    retry_after = _parse_retry_after(resp.headers.get("Retry-After"))
                    raise SelectraRateLimitError(
                        "Rate limited by the Selectra API.",
                        status=429,
                        retry_after=retry_after,
                    )
                if 500 <= resp.status < 600:
                    raise SelectraServerError(
                        f"Server error {resp.status}",
                        status=resp.status,
                    )
                data = await resp.json()
                if resp.status in (400, 422):
                    message = data.get("message", "Unknown API error")
                    raise SelectraApiError(message, status=resp.status)
                resp.raise_for_status()
                return data
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            # A timeout or an answer that is not JSON is no client error to
            # aiohttp, but it is a failed request all the same.
            raise SelectraApiError(f"API request failed: {str(err) or type(err).__name__}") from err

    async def qualify(
        self, inputs: dict[str, Any], lang: str | None = None
    ) -> dict[str, Any]:
        """Call POST /planning/qualification with the given inputs.

        Returns the full qualification response containing done, questions, and inputs.
        """
        payload = {**inputs}
        if lang:
            payload["lang"] = lang
        return await self._request("POST", "/planning/qualification", json_data=payload)

    async def get_details(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Call POST /planning/details with qualification inputs.

        Returns offer details including features.
        """
        return normalize_details(
            await self._request("POST", "/planning/details", json_data=inputs)
        )

    async def get_prices(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Call POST /planning/prices with qualification inputs.

        Returns prices, next_update, currency, and optional requalification_reason.
        """
        data = await self._request("POST", "/planning/prices", json_data=inputs)

        requalification_reason = data.get("requalification_reason")
        if requalification_reason:
            raise SelectraRequalificationError(requalification_reason)

        return data

    async def get_demand_response(self) -> dict[str, Any]:
        """Call GET /planning/demand-response: today's and tomorrow's day of every calendar."""
        return await self._request("GET", "/planning/demand-response")
