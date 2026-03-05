from __future__ import annotations

from typing import Any

import httpx

from .exceptions import MpesaQueryError, MpesaSTKError, MpesaTimeoutError
from .utils import generate_password, generate_timestamp, normalize_phone

SANDBOX_STK_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
PRODUCTION_STK_URL = "https://api.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

SANDBOX_QUERY_URL = "https://sandbox.safaricom.co.ke/mpesa/stkpushquery/v1/query"
PRODUCTION_QUERY_URL = "https://api.safaricom.co.ke/mpesa/stkpushquery/v1/query"


class STKPush:
    """Handles STK Push initiation and status queries."""

    def __init__(
        self,
        shortcode: str,
        passkey: str,
        callback_url: str,
        environment: str = "sandbox",
    ) -> None:
        self.shortcode = shortcode
        self.passkey = passkey
        self.callback_url = callback_url
        self.environment = environment

    @property
    def _stk_url(self) -> str:
        if self.environment == "production":
            return PRODUCTION_STK_URL
        return SANDBOX_STK_URL

    @property
    def _query_url(self) -> str:
        if self.environment == "production":
            return PRODUCTION_QUERY_URL
        return SANDBOX_QUERY_URL

    def _build_payload(
        self,
        phone: str,
        amount: int,
        account_reference: str,
        transaction_desc: str,
        timestamp: str,
        password: str,
    ) -> dict[str, Any]:
        return {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": self.shortcode,
            "PhoneNumber": phone,
            "CallBackURL": self.callback_url,
            "AccountReference": account_reference,
            "TransactionDesc": transaction_desc,
        }

    async def initiate(
        self,
        client: httpx.AsyncClient,
        token: str,
        phone: str,
        amount: int,
        account_reference: str = "Payment",
        transaction_desc: str = "Payment",
    ) -> dict[str, Any]:
        """Initiate an STK Push request. Returns the raw Safaricom response."""
        phone = normalize_phone(phone)
        timestamp = generate_timestamp()
        password = generate_password(self.shortcode, self.passkey, timestamp)
        payload = self._build_payload(
            phone, amount, account_reference, transaction_desc, timestamp, password
        )

        try:
            response = await client.post(
                self._stk_url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaTimeoutError("STK Push request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaSTKError(f"STK Push request failed: {exc}") from exc

        data = response.json()

        if response.status_code != 200 or data.get("ResponseCode") != "0":
            raise MpesaSTKError(
                data.get("errorMessage") or data.get("ResponseDescription", "STK Push failed"),
                status_code=response.status_code,
            )

        return data

    def initiate_sync(
        self,
        client: httpx.Client,
        token: str,
        phone: str,
        amount: int,
        account_reference: str = "Payment",
        transaction_desc: str = "Payment",
    ) -> dict[str, Any]:
        """Synchronous STK Push initiation."""
        phone = normalize_phone(phone)
        timestamp = generate_timestamp()
        password = generate_password(self.shortcode, self.passkey, timestamp)
        payload = self._build_payload(
            phone, amount, account_reference, transaction_desc, timestamp, password
        )

        try:
            response = client.post(
                self._stk_url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaTimeoutError("STK Push request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaSTKError(f"STK Push request failed: {exc}") from exc

        data = response.json()

        if response.status_code != 200 or data.get("ResponseCode") != "0":
            raise MpesaSTKError(
                data.get("errorMessage") or data.get("ResponseDescription", "STK Push failed"),
                status_code=response.status_code,
            )

        return data

    async def query(
        self,
        client: httpx.AsyncClient,
        token: str,
        checkout_request_id: str,
    ) -> dict[str, Any]:
        """Query the status of an STK Push transaction."""
        timestamp = generate_timestamp()
        password = generate_password(self.shortcode, self.passkey, timestamp)

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        }

        try:
            response = await client.post(
                self._query_url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaTimeoutError("Query request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaQueryError(f"Query request failed: {exc}") from exc

        data = response.json()

        if response.status_code != 200:
            raise MpesaQueryError(
                data.get("errorMessage") or data.get("ResponseDescription", "Query failed"),
                status_code=response.status_code,
            )

        return data

    def query_sync(
        self,
        client: httpx.Client,
        token: str,
        checkout_request_id: str,
    ) -> dict[str, Any]:
        """Synchronous transaction status query."""
        timestamp = generate_timestamp()
        password = generate_password(self.shortcode, self.passkey, timestamp)

        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id,
        }

        try:
            response = client.post(
                self._query_url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.TimeoutException as exc:
            raise MpesaTimeoutError("Query request timed out") from exc
        except httpx.RequestError as exc:
            raise MpesaQueryError(f"Query request failed: {exc}") from exc

        data = response.json()

        if response.status_code != 200:
            raise MpesaQueryError(
                data.get("errorMessage") or data.get("ResponseDescription", "Query failed"),
                status_code=response.status_code,
            )

        return data
