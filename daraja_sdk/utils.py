from __future__ import annotations

import base64
import re
from datetime import datetime


def generate_timestamp() -> str:
    """Return current timestamp in YYYYMMDDHHmmss format."""
    return datetime.now().strftime("%Y%m%d%H%M%S")


def generate_password(shortcode: str, passkey: str, timestamp: str) -> str:
    """Generate the STK Push password by base64-encoding shortcode+passkey+timestamp."""
    raw = f"{shortcode}{passkey}{timestamp}"
    return base64.b64encode(raw.encode()).decode()


def normalize_phone(phone: str) -> str:
    """Normalize a Kenyan phone number to the 2547XXXXXXXX format.

    Accepts:
        - 07XXXXXXXX
        - +2547XXXXXXXX
        - 2547XXXXXXXX
        - 01XXXXXXXX (Safaricom Fibre / newer numbers)
    """
    phone = re.sub(r"\s+", "", phone)

    if phone.startswith("+"):
        phone = phone[1:]

    if phone.startswith("0"):
        phone = "254" + phone[1:]

    if not re.fullmatch(r"254\d{9}", phone):
        raise ValueError(
            f"Invalid Kenyan phone number: {phone!r}. "
            "Expected format: 07XXXXXXXX, +2547XXXXXXXX, or 2547XXXXXXXX"
        )

    return phone
