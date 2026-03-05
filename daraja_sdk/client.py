from __future__ import annotations

from typing import Any

import httpx

from .auth import AuthManager
from .stk import STKPush


class MpesaClient:
    """Main entry point for the Daraja SDK.

    Usage (async)::

        async with MpesaClient(...) as client:
            result = await client.stk_push(phone="0712345678", amount=100)

    Usage (sync)::

        with MpesaClient(...) as client:
            result = client.stk_push_sync(phone="0712345678", amount=100)
    """

    def __init__(
        self,
        consumer_key: str,
        consumer_secret: str,
        shortcode: str,
        passkey: str,
        callback_url: str,
        environment: str = "sandbox",
        timeout: float = 30.0,
    ) -> None:
        self.environment = environment
        self._auth = AuthManager(consumer_key, consumer_secret, environment)
        self._stk = STKPush(shortcode, passkey, callback_url, environment)
        self._timeout = timeout

        # Lazy-initialised clients
        self._async_client: httpx.AsyncClient | None = None
        self._sync_client: httpx.Client | None = None

    # ------------------------------------------------------------------
    # Context manager support
    # ------------------------------------------------------------------

    async def __aenter__(self) -> MpesaClient:
        self._async_client = httpx.AsyncClient(timeout=self._timeout, http2=True)
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None

    def __enter__(self) -> MpesaClient:
        self._sync_client = httpx.Client(timeout=self._timeout, http2=True)
        return self

    def __exit__(self, *_: Any) -> None:
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    # ------------------------------------------------------------------
    # Async API
    # ------------------------------------------------------------------

    @property
    def _aclient(self) -> httpx.AsyncClient:
        if self._async_client is None:
            raise RuntimeError(
                "MpesaClient must be used as an async context manager: "
                "`async with MpesaClient(...) as client:`"
            )
        return self._async_client

    async def stk_push(
        self,
        phone: str,
        amount: int,
        account_reference: str = "Payment",
        transaction_desc: str = "Payment",
    ) -> dict[str, Any]:
        """Initiate an STK Push and return the Safaricom response."""
        token = await self._auth.get_token(self._aclient)
        return await self._stk.initiate(
            self._aclient, token, phone, amount, account_reference, transaction_desc
        )

    async def query_stk(self, checkout_request_id: str) -> dict[str, Any]:
        """Query the status of an STK Push transaction."""
        token = await self._auth.get_token(self._aclient)
        return await self._stk.query(self._aclient, token, checkout_request_id)

    # ------------------------------------------------------------------
    # Sync API
    # ------------------------------------------------------------------

    @property
    def _sclient(self) -> httpx.Client:
        if self._sync_client is None:
            raise RuntimeError(
                "MpesaClient must be used as a sync context manager: "
                "`with MpesaClient(...) as client:`"
            )
        return self._sync_client

    def stk_push_sync(
        self,
        phone: str,
        amount: int,
        account_reference: str = "Payment",
        transaction_desc: str = "Payment",
    ) -> dict[str, Any]:
        """Synchronous STK Push."""
        token = self._auth.get_token_sync(self._sclient)
        return self._stk.initiate_sync(
            self._sclient, token, phone, amount, account_reference, transaction_desc
        )

    def query_stk_sync(self, checkout_request_id: str) -> dict[str, Any]:
        """Synchronous transaction status query."""
        token = self._auth.get_token_sync(self._sclient)
        return self._stk.query_sync(self._sclient, token, checkout_request_id)
