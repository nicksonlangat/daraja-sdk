from __future__ import annotations

import json
import logging
from typing import Any

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import STKPushCallback, STKPushRequest
from .signals import payment_received

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def stk_callback(request: HttpRequest) -> JsonResponse:
    """Receive and persist Safaricom STK Push callbacks."""
    try:
        body: dict[str, Any] = json.loads(request.body)
    except json.JSONDecodeError as exc:
        logger.error("Invalid JSON in STK callback: %s", exc)
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid JSON"}, status=400)

    try:
        stk_callback_data = body["Body"]["stkCallback"]
        merchant_request_id = stk_callback_data["MerchantRequestID"]
        checkout_request_id = stk_callback_data["CheckoutRequestID"]
        result_code = int(stk_callback_data["ResultCode"])
        result_desc = stk_callback_data["ResultDesc"]
    except (KeyError, TypeError, ValueError) as exc:
        logger.error("Malformed STK callback payload: %s", exc)
        return JsonResponse({"ResultCode": 1, "ResultDesc": "Malformed payload"}, status=400)

    # Parse metadata items (only present on success)
    metadata: dict[str, Any] = {}
    if result_code == 0:
        items = (
            stk_callback_data.get("CallbackMetadata", {}).get("Item", [])
        )
        for item in items:
            metadata[item["Name"]] = item.get("Value")

    # Link to the originating request if it exists
    request_obj = STKPushRequest.objects.filter(
        checkout_request_id=checkout_request_id
    ).first()

    callback = STKPushCallback.objects.create(
        request=request_obj,
        merchant_request_id=merchant_request_id,
        checkout_request_id=checkout_request_id,
        result_code=result_code,
        result_desc=result_desc,
        amount=metadata.get("Amount"),
        mpesa_receipt_number=metadata.get("MpesaReceiptNumber", ""),
        transaction_date=str(metadata.get("TransactionDate", "")),
        phone=str(metadata.get("PhoneNumber", "")),
        raw_payload=body,
    )

    if callback.is_successful:
        payment_received.send(sender=STKPushCallback, callback=callback)

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
