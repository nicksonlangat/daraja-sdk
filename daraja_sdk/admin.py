from __future__ import annotations

from django.contrib import admin

from .models import STKPushCallback, STKPushRequest


@admin.register(STKPushRequest)
class STKPushRequestAdmin(admin.ModelAdmin):
    list_display = (
        "checkout_request_id",
        "phone",
        "amount",
        "account_reference",
        "response_code",
        "created_at",
    )
    search_fields = ("checkout_request_id", "merchant_request_id", "phone")
    list_filter = ("response_code", "created_at")
    readonly_fields = (
        "merchant_request_id",
        "checkout_request_id",
        "phone",
        "amount",
        "account_reference",
        "transaction_desc",
        "response_code",
        "response_description",
        "customer_message",
        "created_at",
    )
    ordering = ("-created_at",)


@admin.register(STKPushCallback)
class STKPushCallbackAdmin(admin.ModelAdmin):
    list_display = (
        "checkout_request_id",
        "result_code",
        "result_desc",
        "mpesa_receipt_number",
        "amount",
        "phone",
        "received_at",
    )
    search_fields = ("checkout_request_id", "merchant_request_id", "mpesa_receipt_number", "phone")
    list_filter = ("result_code", "received_at")
    readonly_fields = (
        "request",
        "merchant_request_id",
        "checkout_request_id",
        "result_code",
        "result_desc",
        "amount",
        "mpesa_receipt_number",
        "transaction_date",
        "phone",
        "raw_payload",
        "received_at",
    )
    ordering = ("-received_at",)
