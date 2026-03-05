from __future__ import annotations

import pytest

from daraja_sdk.utils import generate_password, generate_timestamp, normalize_phone


class TestGenerateTimestamp:
    def test_format(self) -> None:
        ts = generate_timestamp()
        assert len(ts) == 14
        assert ts.isdigit()


class TestGeneratePassword:
    def test_known_value(self) -> None:
        import base64

        shortcode = "174379"
        passkey = "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"
        timestamp = "20160216165627"
        expected = base64.b64encode(
            f"{shortcode}{passkey}{timestamp}".encode()
        ).decode()
        assert generate_password(shortcode, passkey, timestamp) == expected


class TestNormalizePhone:
    @pytest.mark.parametrize(
        "input_phone, expected",
        [
            ("0712345678", "254712345678"),
            ("+254712345678", "254712345678"),
            ("254712345678", "254712345678"),
            ("0110123456", "254110123456"),
        ],
    )
    def test_valid_numbers(self, input_phone: str, expected: str) -> None:
        assert normalize_phone(input_phone) == expected

    @pytest.mark.parametrize(
        "bad_phone",
        ["123", "0712", "+1234567890123", "not-a-number"],
    )
    def test_invalid_numbers(self, bad_phone: str) -> None:
        with pytest.raises(ValueError):
            normalize_phone(bad_phone)
