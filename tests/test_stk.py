from __future__ import annotations

import pytest
import respx
from httpx import AsyncClient, Response

from daraja_sdk.exceptions import MpesaSTKError, MpesaTimeoutError
from daraja_sdk.stk import STKPush

SANDBOX_STK_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
SANDBOX_QUERY_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpushquery/v1/query"

SUCCESS_STK_RESPONSE = {
    "MerchantRequestID": "29115-34620561-1",
    "CheckoutRequestID": "ws_CO_191220191020363925",
    "ResponseCode": "0",
    "ResponseDescription": "Success. Request accepted for processing",
    "CustomerMessage": "Success. Request accepted for processing",
}

SUCCESS_QUERY_RESPONSE = {
    "ResponseCode": "0",
    "ResponseDescription": "The service request has been accepted successfully",
    "MerchantRequestID": "29115-34620561-1",
    "CheckoutRequestID": "ws_CO_191220191020363925",
    "ResultCode": "0",
    "ResultDesc": "The service request is processed successfully.",
}


@pytest.fixture
def stk() -> STKPush:
    return STKPush(
        shortcode="174379",
        passkey="bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919",
        callback_url="https://example.com/mpesa/callback/",
        environment="sandbox",
    )


@pytest.mark.asyncio
class TestSTKPushInitiate:
    @respx.mock
    async def test_initiate_success(self, stk: STKPush) -> None:
        respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(200, json=SUCCESS_STK_RESPONSE)
        )
        async with AsyncClient() as client:
            result = await stk.initiate(client, "fake_token", "0712345678", 100)
        assert result["ResponseCode"] == "0"
        assert result["CheckoutRequestID"] == "ws_CO_191220191020363925"

    @respx.mock
    async def test_initiate_normalises_phone(self, stk: STKPush) -> None:
        route = respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(200, json=SUCCESS_STK_RESPONSE)
        )
        async with AsyncClient() as client:
            await stk.initiate(client, "fake_token", "+254712345678", 100)
        request_body = route.calls[0].request
        import json
        payload = json.loads(request_body.content)
        assert payload["PhoneNumber"] == "254712345678"

    @respx.mock
    async def test_initiate_failure_response_code(self, stk: STKPush) -> None:
        respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(
                200,
                json={
                    "ResponseCode": "1",
                    "ResponseDescription": "The initiator information is invalid.",
                    "errorMessage": "The initiator information is invalid.",
                },
            )
        )
        async with AsyncClient() as client:
            with pytest.raises(MpesaSTKError):
                await stk.initiate(client, "fake_token", "0712345678", 100)

    @respx.mock
    async def test_initiate_http_error(self, stk: STKPush) -> None:
        respx.post(SANDBOX_STK_URL).mock(
            return_value=Response(400, json={"errorMessage": "Bad Request"})
        )
        async with AsyncClient() as client:
            with pytest.raises(MpesaSTKError):
                await stk.initiate(client, "fake_token", "0712345678", 100)

    async def test_initiate_invalid_phone(self, stk: STKPush) -> None:
        with pytest.raises(ValueError):
            await stk.initiate(None, "token", "invalid", 100)  # type: ignore[arg-type]


@pytest.mark.asyncio
class TestSTKPushQuery:
    @respx.mock
    async def test_query_success(self, stk: STKPush) -> None:
        respx.post(SANDBOX_QUERY_URL).mock(
            return_value=Response(200, json=SUCCESS_QUERY_RESPONSE)
        )
        async with AsyncClient() as client:
            result = await stk.query(client, "fake_token", "ws_CO_191220191020363925")
        assert result["ResultCode"] == "0"

    @respx.mock
    async def test_query_http_error(self, stk: STKPush) -> None:
        respx.post(SANDBOX_QUERY_URL).mock(
            return_value=Response(500, json={"errorMessage": "Server Error"})
        )
        async with AsyncClient() as client:
            with pytest.raises(Exception):
                await stk.query(client, "fake_token", "ws_CO_191220191020363925")
