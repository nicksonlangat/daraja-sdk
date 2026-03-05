from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import daraja_sdk.fastapi as daraja_fastapi
from daraja_sdk.client import MpesaClient
from daraja_sdk.exceptions import MpesaSTKError
from daraja_sdk.fastapi import router, set_client


@pytest.fixture(autouse=True)
def reset_client() -> None:
    """Reset the module-level client between tests."""
    daraja_fastapi._client_instance = None
    yield
    daraja_fastapi._client_instance = None


@pytest.fixture
def app() -> FastAPI:
    application = FastAPI()
    application.include_router(router)
    return application


@pytest.fixture
def mock_mpesa_client() -> MpesaClient:
    client = MagicMock(spec=MpesaClient)
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=None)
    return client


class TestSTKPushEndpoint:
    def test_initiate_success(self, app: FastAPI, mock_mpesa_client: MpesaClient) -> None:
        mock_mpesa_client.stk_push = AsyncMock(  # type: ignore[method-assign]
            return_value={
                "MerchantRequestID": "req-1",
                "CheckoutRequestID": "chk-1",
                "ResponseCode": "0",
                "ResponseDescription": "Success",
                "CustomerMessage": "Success",
            }
        )
        set_client(mock_mpesa_client)

        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/push",
                json={"phone": "0712345678", "amount": 100},
            )
        assert response.status_code == 200
        data = response.json()
        assert data["checkout_request_id"] == "chk-1"

    def test_initiate_invalid_phone(self, app: FastAPI, mock_mpesa_client: MpesaClient) -> None:
        set_client(mock_mpesa_client)
        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/push",
                json={"phone": "not-a-phone", "amount": 100},
            )
        assert response.status_code == 422

    def test_initiate_invalid_amount(self, app: FastAPI, mock_mpesa_client: MpesaClient) -> None:
        set_client(mock_mpesa_client)
        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/push",
                json={"phone": "0712345678", "amount": 0},
            )
        assert response.status_code == 422

    def test_initiate_daraja_error_returns_502(
        self, app: FastAPI, mock_mpesa_client: MpesaClient
    ) -> None:
        mock_mpesa_client.stk_push = AsyncMock(  # type: ignore[method-assign]
            side_effect=MpesaSTKError("STK failed")
        )
        set_client(mock_mpesa_client)
        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/push",
                json={"phone": "0712345678", "amount": 100},
            )
        assert response.status_code == 502

    def test_no_client_registered_raises_500(self, app: FastAPI) -> None:
        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/push",
                json={"phone": "0712345678", "amount": 100},
            )
        assert response.status_code == 500


class TestSTKCallbackEndpoint:
    def test_callback_accepted(self, app: FastAPI) -> None:
        with TestClient(app) as tc:
            response = tc.post(
                "/mpesa/stk/callback",
                json={"Body": {"stkCallback": {"ResultCode": 0}}},
            )
        assert response.status_code == 200
        assert response.json()["ResultCode"] == 0


class TestQueryEndpoint:
    def test_query_success(self, app: FastAPI, mock_mpesa_client: MpesaClient) -> None:
        mock_mpesa_client.query_stk = AsyncMock(  # type: ignore[method-assign]
            return_value={
                "MerchantRequestID": "req-1",
                "CheckoutRequestID": "chk-1",
                "ResponseCode": "0",
                "ResponseDescription": "Success",
                "ResultCode": "0",
                "ResultDesc": "Processed",
            }
        )
        set_client(mock_mpesa_client)
        with TestClient(app) as tc:
            response = tc.get("/mpesa/stk/chk-1")
        assert response.status_code == 200
        assert response.json()["result_code"] == "0"

    def test_query_daraja_error(self, app: FastAPI, mock_mpesa_client: MpesaClient) -> None:
        mock_mpesa_client.query_stk = AsyncMock(  # type: ignore[method-assign]
            side_effect=MpesaSTKError("Query failed")
        )
        set_client(mock_mpesa_client)
        with TestClient(app) as tc:
            response = tc.get("/mpesa/stk/bad-id")
        assert response.status_code == 502
