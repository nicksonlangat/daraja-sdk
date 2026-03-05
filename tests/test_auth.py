from __future__ import annotations

import pytest
import respx
from httpx import AsyncClient, Response

from daraja_sdk.auth import AuthManager
from daraja_sdk.exceptions import MpesaAuthError

SANDBOX_AUTH_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate"


@pytest.fixture
def auth() -> AuthManager:
    return AuthManager(
        consumer_key="test_key",
        consumer_secret="test_secret",
        environment="sandbox",
    )


@pytest.mark.asyncio
class TestAuthManager:
    @respx.mock
    async def test_get_token_success(self, auth: AuthManager) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(
                200,
                json={"access_token": "abc123", "expires_in": "3600"},
            )
        )
        async with AsyncClient() as client:
            token = await auth.get_token(client)
        assert token == "abc123"

    @respx.mock
    async def test_token_cached(self, auth: AuthManager) -> None:
        route = respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(
                200,
                json={"access_token": "abc123", "expires_in": "3600"},
            )
        )
        async with AsyncClient() as client:
            await auth.get_token(client)
            await auth.get_token(client)  # should use cache
        assert route.call_count == 1

    @respx.mock
    async def test_get_token_http_error(self, auth: AuthManager) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(401, json={"error": "invalid_client"})
        )
        async with AsyncClient() as client:
            with pytest.raises(MpesaAuthError):
                await auth.get_token(client)

    @respx.mock
    async def test_get_token_missing_token_field(self, auth: AuthManager) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(200, json={"expires_in": "3600"})
        )
        async with AsyncClient() as client:
            with pytest.raises(MpesaAuthError, match="No access_token"):
                await auth.get_token(client)
