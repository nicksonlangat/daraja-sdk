from __future__ import annotations

from django.dispatch import Signal

# Fired after a successful STK Push callback is saved.
# Provides: sender=STKPushCallback, callback=<STKPushCallback instance>
payment_received = Signal()
