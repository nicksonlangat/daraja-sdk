from __future__ import annotations

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.CreateModel(
            name="STKPushRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("merchant_request_id", models.CharField(max_length=100, unique=True)),
                ("checkout_request_id", models.CharField(db_index=True, max_length=100, unique=True)),
                ("phone", models.CharField(max_length=20)),
                ("amount", models.PositiveIntegerField()),
                ("account_reference", models.CharField(max_length=100)),
                ("transaction_desc", models.CharField(blank=True, max_length=255)),
                ("response_code", models.CharField(max_length=10)),
                ("response_description", models.TextField(blank=True)),
                ("customer_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="STKPushCallback",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "request",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="callback",
                        to="daraja_sdk.stkpushrequest",
                        to_field="checkout_request_id",
                    ),
                ),
                ("merchant_request_id", models.CharField(max_length=100)),
                ("checkout_request_id", models.CharField(db_index=True, max_length=100)),
                ("result_code", models.IntegerField()),
                ("result_desc", models.TextField()),
                ("amount", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("mpesa_receipt_number", models.CharField(blank=True, max_length=50)),
                ("transaction_date", models.CharField(blank=True, max_length=20)),
                ("phone", models.CharField(blank=True, max_length=20)),
                ("raw_payload", models.JSONField(default=dict)),
                ("received_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-received_at"]},
        ),
    ]
