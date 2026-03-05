from __future__ import annotations

from django.db import models


class STKPushRequest(models.Model):
    """Records every STK Push initiation sent to Safaricom."""

    merchant_request_id = models.CharField(max_length=100, unique=True)
    checkout_request_id = models.CharField(max_length=100, unique=True, db_index=True)
    phone = models.CharField(max_length=20)
    amount = models.PositiveIntegerField()
    account_reference = models.CharField(max_length=100)
    transaction_desc = models.CharField(max_length=255, blank=True)
    response_code = models.CharField(max_length=10)
    response_description = models.TextField(blank=True)
    customer_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"STKPushRequest({self.checkout_request_id}, KES {self.amount})"


class STKPushCallback(models.Model):
    """Records every callback received from Safaricom after an STK Push."""

    class ResultCode(models.IntegerChoices):
        SUCCESS = 0, "Success"
        INSUFFICIENT_FUNDS = 1, "Insufficient Funds"
        LESS_THAN_MINIMUM = 2, "Less Than Minimum Transaction Value"
        MORE_THAN_MAXIMUM = 3, "More Than Maximum Transaction Value"
        WOULD_EXCEED_DAILY_LIMIT = 4, "Would Exceed Daily Transfer Limit"
        WOULD_EXCEED_MINIMUM_BALANCE = 5, "Would Exceed Minimum Account Balance"
        UNRESOLVED = 6, "Unresolved Primary Party"
        DEBIT_ACCOUNT_INVALID = 7, "Debit Account Invalid"
        CREDIT_ACCOUNT_INVALID = 8, "Credit Account Invalid"
        DEBIT_ACCOUNT_NOT_ALLOWED = 9, "Debit Account Not Allowed To Transact"
        CREDIT_ACCOUNT_NOT_ALLOWED = 10, "Credit Account Not Allowed To Transact"
        WOULD_EXCEED_MAXIMUM_BALANCE = 11, "Would Exceed Maximum Account Balance"
        CANCELLED_BY_USER = 1032, "Request Cancelled By User"
        REQUEST_TIMEOUT = 1037, "DS Timeout User Cannot Be Reached"
        INVALID_MSISDN = 2001, "Invalid MSISDN"

    request = models.OneToOneField(
        STKPushRequest,
        on_delete=models.CASCADE,
        related_name="callback",
        null=True,
        blank=True,
        to_field="checkout_request_id",
    )
    merchant_request_id = models.CharField(max_length=100)
    checkout_request_id = models.CharField(max_length=100, db_index=True)
    result_code = models.IntegerField()
    result_desc = models.TextField()
    # Populated only on success (result_code == 0)
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    transaction_date = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    raw_payload = models.JSONField(default=dict)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    @property
    def is_successful(self) -> bool:
        return self.result_code == 0

    def __str__(self) -> str:
        status = "SUCCESS" if self.is_successful else f"FAILED({self.result_code})"
        return f"STKPushCallback({self.checkout_request_id}, {status})"
