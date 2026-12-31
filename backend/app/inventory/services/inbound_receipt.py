"""Application service and helpers for inbound inventory receipts."""

from __future__ import annotations

from datetime import date, datetime

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from app.inventory.models import InboundReceipt
from app.inventory.services.warehouse import validate_warehouse_active


def _normalize_text(
    value: str, *, field: str, label: str, max_length: int, required: bool
) -> str:
    if not isinstance(value, str):
        raise ValidationError({field: f"{label} must be a string."})
    normalized = value.strip()
    if required and not normalized:
        raise ValidationError({field: f"{label} is required."})
    if len(normalized) > max_length:
        message = f"{label} must be at most {max_length} characters."
        raise ValidationError({field: message})
    return normalized


def validate_inbound_receipt_supplier(supplier: str) -> str:
    return _normalize_text(
        supplier,
        field="supplier",
        label="Supplier",
        max_length=InboundReceipt._meta.get_field("supplier").max_length,
        required=True,
    )


def validate_inbound_receipt_reference_document(
    reference_document: str,
) -> str:
    return _normalize_text(
        reference_document,
        field="reference_document",
        label="Reference document",
        max_length=InboundReceipt._meta.get_field("reference_document").max_length,
        required=False,
    )


def validate_inbound_receipt_date(value: date | None) -> date:
    if value is None:
        return timezone.localdate()
    if isinstance(value, datetime) or not isinstance(value, date):
        raise ValidationError({"date": "Receipt date must be a valid date."})
    return value


class InboundReceiptService:
    """Service layer for validated inbound receipt header operations."""

    @classmethod
    def create_inbound_receipt(
        cls,
        *,
        supplier: str,
        warehouse,
        reference_document: str = "",
        date: date | None = None,
    ) -> InboundReceipt:
        normalized_supplier = validate_inbound_receipt_supplier(supplier)
        normalized_reference = validate_inbound_receipt_reference_document(
            reference_document
        )
        receipt_date = validate_inbound_receipt_date(date)

        with transaction.atomic():
            validate_warehouse_active(warehouse)
            receipt = InboundReceipt(
                supplier=normalized_supplier,
                warehouse=warehouse,
                reference_document=normalized_reference,
                date=receipt_date,
                status=InboundReceipt.Status.DRAFT,
            )
            receipt.full_clean()
            receipt.save()
        return receipt

    @classmethod
    def get_inbound_receipts(cls):
        """Return receipt headers in deterministic order with warehouses."""
        return InboundReceipt.objects.select_related("warehouse")
