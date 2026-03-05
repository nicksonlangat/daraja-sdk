from __future__ import annotations

import pytest
import respx
from httpx import Response

from daraja_sdk import MpesaClient

SANDBOX_AUTH_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate"
SANDBOX_STK_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
SANDBOX_QUERY_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpushquery/v1/query"


@pytest.fixture
def client() -> MpesaClient:
    return MpesaClient(
        consumer_key="test_key",
        consumer_secret="test_secret",
        shortcode="174379",
        passkey="bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919",
        callback_url="https://example.com/mpesa/callback/",
        environment="sandbox",
    )


@pytest.mark.asyncio
class TestMpesaClientAsync:
    @respx.mock
    async def test_stk_push_end_to_end(self, client: MpesaClient) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(200, json={"access_token": "tok", "expires_in": "3600"})
        )
        respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(
                200,
                json={
                    "MerchantRequestID": "req-1",
                    "CheckoutRequestID": "chk-1",
                    "ResponseCode": "0",
                    "ResponseDescription": "Success",
                    "CustomerMessage": "Success",
                },
            )
        )
        async with client:
            result = await client.stk_push("0712345678", 500)
        assert result["CheckoutRequestID"] == "chk-1"

    @respx.mock
    async def test_query_stk_end_to_end(self, client: MpesaClient) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(200, json={"access_token": "tok", "expires_in": "3600"})
        )
        respx.post(SANDBOX_QUERY_URL).mock(
            return_value=Response(
                200,
                json={
                    "ResponseCode": "0",
                    "ResponseDescription": "Success",
                    "MerchantRequestID": "req-1",
                    "CheckoutRequestID": "chk-1",
                    "ResultCode": "0",
                    "ResultDesc": "Processed",
                },
            )
        )
        async with client:
            result = await client.query_stk("chk-1")
        assert result["ResultCode"] == "0"

    async def test_raises_without_context_manager(self, client: MpesaClient) -> None:
        with pytest.raises(RuntimeError, match="async context manager"):
            await client.stk_push("0712345678", 100)


class TestMpesaClientSync:
    @respx.mock
    def test_stk_push_sync(self, client: MpesaClient) -> None:
        respx.get(SANDBOX_AUTH_URL).mock(
            return_value=Response(200, json={"access_token": "tok", "expires_in": "3600"})
        )
        respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(
                200,
                json={
                    "MerchantRequestID": "req-1",
                    "CheckoutRequestID": "chk-1",
                    "ResponseCode": "0",
                    "ResponseDescription": "Success",
                    "CustomerMessage": "Success",
                },
            )
        )
        with client:
            result = client.stk_push_sync("0712345678", 500)
        assert result["CheckoutRequestID"] == "chk-1"

    def test_raises_without_context_manager(self, client: MpesaClient) -> None:
        with pytest.raises(RuntimeError, match="sync context manager"):
            client.stk_push_sync("0712345678", 100)
