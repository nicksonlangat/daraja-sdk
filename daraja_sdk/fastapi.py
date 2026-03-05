from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

from .client import MpesaClient
from .exceptions import DarajaError
from .utils import normalize_phone

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mpesa", tags=["mpesa"])

# ---------------------------------------------------------------------------
# Payment hook — register an async handler to be called on successful payment
# ---------------------------------------------------------------------------

PaymentHandler = Callable[[dict[str, Any]], Awaitable[None]]
_payment_handler: PaymentHandler | None = None


def on_payment_received(handler: PaymentHandler) -> PaymentHandler:
    """Decorator to register an async handler called on every successful STK callback.

    Example::

        @daraja_fastapi.on_payment_received
        async def handle_payment(data: dict) -> None:
            print(data["phone"], data["amount"], data["receipt"])
    """
    global _payment_handler
    _payment_handler = handler
    return handler

# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------


class STKPushRequest(BaseModel):
    phone: str
    amount: int
    account_reference: str = "Payment"
    transaction_desc: str = "Payment"

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: int) -> int:
        if v < 1:
            raise ValueError("amount must be at least 1")
        return v


class STKPushResponse(BaseModel):
    merchant_request_id: str
    checkout_request_id: str
    response_code: str
    response_description: str
    customer_message: str


class STKCallbackItem(BaseModel):
    Name: str
    Value: Any = None


class STKCallbackMetadata(BaseModel):
    Item: list[STKCallbackItem] = []


class STKCallbackBody(BaseModel):
    MerchantRequestID: str
    CheckoutRequestID: str
    ResultCode: int
    ResultDesc: str
    CallbackMetadata: STKCallbackMetadata | None = None


class STKCallbackPayload(BaseModel):
    Body: dict[str, STKCallbackBody]


class QueryResponse(BaseModel):
    merchant_request_id: str
    checkout_request_id: str
    response_code: str
    response_description: str
    result_code: str
    result_desc: str


# ---------------------------------------------------------------------------
# Dependency — override this in your app to provide a configured MpesaClient
# ---------------------------------------------------------------------------

_client_instance: MpesaClient | None = None


def set_client(client: MpesaClient) -> None:
    """Register the MpesaClient instance used by the FastAPI router."""
    global _client_instance
    _client_instance = client


def get_client() -> MpesaClient:
    if _client_instance is None:
        raise RuntimeError(
            "No MpesaClient registered. Call daraja_sdk.fastapi.set_client(client) "
            "during app startup."
        )
    return _client_instance


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/stk/push", response_model=STKPushResponse)
async def initiate_stk_push(payload: STKPushRequest) -> STKPushResponse:
    """Initiate an STK Push prompt on the customer's phone."""
    try:
        client = get_client()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    try:
        async with client:
            data = await client.stk_push(
                phone=payload.phone,
                amount=payload.amount,
                account_reference=payload.account_reference,
                transaction_desc=payload.transaction_desc,
            )
    except DarajaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return STKPushResponse(
        merchant_request_id=data["MerchantRequestID"],
        checkout_request_id=data["CheckoutRequestID"],
        response_code=data["ResponseCode"],
        response_description=data["ResponseDescription"],
        customer_message=data["CustomerMessage"],
    )


@router.post("/stk/callback/")
async def stk_callback(request: Request) -> dict[str, Any]:
    """Receive, parse, and forward Safaricom STK Push callbacks."""
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc

    logger.info("M-Pesa STK callback received: %s", body)

    try:
        stk = body["Body"]["stkCallback"]
        result_code: int = int(stk["ResultCode"])
        data: dict[str, Any] = {
            "merchant_request_id": stk["MerchantRequestID"],
            "checkout_request_id": stk["CheckoutRequestID"],
            "result_code": result_code,
            "result_desc": stk["ResultDesc"],
            "amount": None,
            "receipt": None,
            "phone": None,
            "transaction_date": None,
        }
        if result_code == 0:
            for item in stk.get("CallbackMetadata", {}).get("Item", []):
                key = item["Name"]
                val = item.get("Value")
                if key == "Amount":
                    data["amount"] = val
                elif key == "MpesaReceiptNumber":
                    data["receipt"] = val
                elif key == "PhoneNumber":
                    data["phone"] = str(val)
                elif key == "TransactionDate":
                    data["transaction_date"] = str(val)

        if result_code == 0 and _payment_handler is not None:
            await _payment_handler(data)

    except (KeyError, TypeError, ValueError):
        logger.exception("Malformed STK callback payload")

    return {"ResultCode": 0, "ResultDesc": "Accepted"}


@router.get("/stk/{checkout_request_id}", response_model=QueryResponse)
async def query_stk_status(checkout_request_id: str) -> QueryResponse:
    """Query the status of an STK Push transaction."""
    try:
        client = get_client()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    try:
        async with client:
            data = await client.query_stk(checkout_request_id)
    except DarajaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return QueryResponse(
        merchant_request_id=data["MerchantRequestID"],
        checkout_request_id=data["CheckoutRequestID"],
        response_code=data["ResponseCode"],
        response_description=data["ResponseDescription"],
        result_code=data["ResultCode"],
        result_desc=data["ResultDesc"],
    )
