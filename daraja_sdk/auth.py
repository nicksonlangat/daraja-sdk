from __future__ import annotations

import base64
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

import httpx

from .exceptions import MpesaAuthError

if TYPE_CHECKING:
    pass

SANDBOX_AUTH_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
PRODUCTION_AUTH_URL = "https://api.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"


@dataclass
class _TokenCache:
    access_token: str = ""
    expires_at: float = 0.0

    def is_valid(self) -> bool:
        return bool(self.access_token) and time.monotonic() < self.expires_at

    def set(self, token: str, expires_in: int) -> None:
        self.access_token = token
        # Subtract 30s buffer so we refresh before actual expiry
        self.expires_at = time.monotonic() + expires_in - 30


class AuthManager:
    """Manages OAuth2 access token lifecycle for the Daraja API."""

    def __init__(
        self,
        consumer_key: str,
        consumer_secret: str,
        environment: str = "sandbox",
    ) -> None:
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.environment = environment
        self._cache = _TokenCache()

    @property
    def _auth_url(self) -> str:
        if self.environment == "production":
            return PRODUCTION_AUTH_URL
        return SANDBOX_AUTH_URL

    @property
    def _basic_auth(self) -> str:
        credentials = f"{self.consumer_key}:{self.consumer_secret}"
        return base64.b64encode(credentials.encode()).decode()

    async def get_token(self, client: httpx.AsyncClient) -> str:
        """Return a valid access token, fetching a new one if needed."""
        if self._cache.is_valid():
            return self._cache.access_token
        return await self._fetch_token(client)

    async def _fetch_token(self, client: httpx.AsyncClient) -> str:
        try:
            response = await client.get(
                self._auth_url,
                headers={"Authorization": f"Basic {self._basic_auth}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaAuthError("Token request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaAuthError(f"Token request failed: {exc}") from exc

        if response.status_code != 200:
            raise MpesaAuthError(
                f"Failed to obtain access token: {response.text}",
                status_code=response.status_code,
            )

        data = response.json()
        token = data.get("access_token")
        expires_in = int(data.get("expires_in", 3600))

        if not token:
            raise MpesaAuthError("No access_token in response")

        self._cache.set(token, expires_in)
        return token

    def get_token_sync(self, client: httpx.Client) -> str:
        """Synchronous version — return a valid access token."""
        if self._cache.is_valid():
            return self._cache.access_token
        return self._fetch_token_sync(client)

    def _fetch_token_sync(self, client: httpx.Client) -> str:
        try:
            response = client.get(
                self._auth_url,
                headers={"Authorization": f"Basic {self._basic_auth}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaAuthError("Token request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaAuthError(f"Token request failed: {exc}") from exc

        if response.status_code != 200:
            raise MpesaAuthError(
                f"Failed to obtain access token: {response.text}",
                status_code=response.status_code,
            )

        data = response.json()
        token = data.get("access_token")
        expires_in = int(data.get("expires_in", 3600))

        if not token:
            raise MpesaAuthError("No access_token in response")

        self._cache.set(token, expires_in)
        return token
