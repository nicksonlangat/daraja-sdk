from __future__ import annotations

from django.urls import path

from .views import stk_callback

app_name = "daraja_sdk"

urlpatterns = [
    path("stk/callback/", stk_callback, name="stk-callback"),
]
