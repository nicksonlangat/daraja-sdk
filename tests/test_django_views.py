from __future__ import annotations

import json

import pytest
from django.test import RequestFactory

pytestmark = pytest.mark.django_db


VALID_SUCCESS_CALLBACK = {
    "Body": {
        "stkCallback": {
            "MerchantRequestID": "req-001",
            "CheckoutRequestID": "chk-001",
            "ResultCode": 0,
            "ResultDesc": "The service request is processed successfully.",
            "CallbackMetadata": {
                "Item": [
                    {"Name": "Amount", "Value": 100},
                    {"Name": "MpesaReceiptNumber", "Value": "NLJ7RT61SV"},
                    {"Name": "TransactionDate", "Value": 20191219102115},
                    {"Name": "PhoneNumber", "Value": 254712345678},
                ]
            },
        }
    }
}

VALID_FAILURE_CALLBACK = {
    "Body": {
        "stkCallback": {
            "MerchantRequestID": "req-002",
            "CheckoutRequestID": "chk-002",
            "ResultCode": 1032,
            "ResultDesc": "Request cancelled by user",
        }
    }
}


@pytest.fixture
def factory() -> RequestFactory:
    return RequestFactory()


def post_callback(factory: RequestFactory, payload: dict) -> object:
    from daraja_sdk.views import stk_callback

    request = factory.post(
        "/mpesa/stk/callback/",
        data=json.dumps(payload),
        content_type="application/json",
    )
    return stk_callback(request)


class TestSTKCallbackView:
    def test_success_callback_creates_records(self, factory: RequestFactory) -> None:
        from daraja_sdk.models import STKPushCallback

        response = post_callback(factory, VALID_SUCCESS_CALLBACK)
        assert response.status_code == 200  # type: ignore[union-attr]
        cb = STKPushCallback.objects.get(checkout_request_id="chk-001")
        assert cb.is_successful
        assert cb.mpesa_receipt_number == "NLJ7RT61SV"
        assert int(cb.amount) == 100

    def test_failure_callback_creates_records(self, factory: RequestFactory) -> None:
        from daraja_sdk.models import STKPushCallback

        response = post_callback(factory, VALID_FAILURE_CALLBACK)
        assert response.status_code == 200  # type: ignore[union-attr]
        cb = STKPushCallback.objects.get(checkout_request_id="chk-002")
        assert not cb.is_successful
        assert cb.result_code == 1032

    def test_invalid_json_returns_400(self, factory: RequestFactory) -> None:
        from daraja_sdk.views import stk_callback

        request = factory.post(
            "/mpesa/stk/callback/",
            data="not json",
            content_type="application/json",
        )
        response = stk_callback(request)
        assert response.status_code == 400  # type: ignore[union-attr]

    def test_malformed_payload_returns_400(self, factory: RequestFactory) -> None:
        response = post_callback(factory, {"wrong": "structure"})
        assert response.status_code == 400  # type: ignore[union-attr]

    def test_payment_received_signal_fired(self, factory: RequestFactory) -> None:
        from daraja_sdk.signals import payment_received

        received: list = []

        def handler(sender, callback, **kw):
            received.append(callback)

        payment_received.connect(handler, weak=False)
        try:
            post_callback(factory, VALID_SUCCESS_CALLBACK)
        finally:
            payment_received.disconnect(handler)

        assert len(received) == 1
        assert received[0].checkout_request_id == "chk-001"

    def test_signal_not_fired_on_failure(self, factory: RequestFactory) -> None:
        from daraja_sdk.signals import payment_received

        received: list = []

        def handler(sender, callback, **kw):
            received.append(callback)

        payment_received.connect(handler, weak=False)
        try:
            post_callback(factory, VALID_FAILURE_CALLBACK)
        finally:
            payment_received.disconnect(handler)

        assert len(received) == 0
