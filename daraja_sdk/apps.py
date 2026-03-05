from __future__ import annotations

from django.apps import AppConfig


class DarajaConfig(AppConfig):
    name = "daraja_sdk"
    label = "daraja_sdk"
    verbose_name = "Daraja M-Pesa"

    def ready(self) -> None:
        # Ensure signals are connected when the app loads
        import daraja_sdk.signals  # noqa: F401
