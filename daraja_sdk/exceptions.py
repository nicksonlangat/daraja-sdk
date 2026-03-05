from __future__ import annotations


class DarajaError(Exception):
    """Base exception for all daraja_sdk errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class MpesaAuthError(DarajaError):
    """Raised when OAuth token acquisition or refresh fails."""


class MpesaSTKError(DarajaError):
    """Raised when an STK Push initiation fails."""


class MpesaCallbackError(DarajaError):
    """Raised when parsing or validating an M-Pesa callback fails."""


class MpesaTimeoutError(DarajaError):
    """Raised when a request to the M-Pesa API times out."""


class MpesaQueryError(DarajaError):
    """Raised when a transaction status query fails."""
