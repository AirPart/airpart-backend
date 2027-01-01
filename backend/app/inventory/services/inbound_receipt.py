"""Application service and helpers for inbound inventory receipts."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from app.inventory.models import InboundReceipt, InboundReceiptItem, Part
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


def _normalize_decimal(
    value,
    *,
    field: str,
    label: str,
    allow_zero: bool,
) -> Decimal:
    if value is None:
        raise ValidationError({field: f"{label} is required."})
    if isinstance(value, bool):
        raise ValidationError({field: f"{label} must be a valid number."})
    if isinstance(value, Decimal):
        normalized = value
    elif isinstance(value, int):
        normalized = Decimal(value)
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValidationError({field: f"{label} is required."})
        try:
            normalized = Decimal(stripped)
        except InvalidOperation as exc:
            raise ValidationError({field: f"{label} must be a valid number."}) from exc
    else:
        raise ValidationError({field: f"{label} must be a valid number."})

    if not normalized.is_finite():
        raise ValidationError({field: f"{label} must be finite."})
    if allow_zero:
        if normalized < 0:
            raise ValidationError({field: f"{label} must be zero or greater."})
    elif normalized <= 0:
        raise ValidationError({field: f"{label} must be greater than zero."})
    return normalized


def validate_inbound_receipt_item_part(part) -> Part:
    if part is None:
        raise ValidationError({"part": "Part is required."})
    if not isinstance(part, Part) or part.pk is None:
        raise ValidationError({"part": "Part must be a saved part."})
    current = Part.objects.filter(pk=part.pk).only("pk", "is_active").first()
    if current is None:
        raise ValidationError({"part": "The selected part does not exist."})
    if not current.is_active:
        raise ValidationError({"part": "The selected part is inactive."})
    return part


def validate_inbound_receipt_quantity(value) -> Decimal:
    return _normalize_decimal(
        value,
        field="quantity",
        label="Quantity",
        allow_zero=False,
    )


def validate_inbound_receipt_unit_price(value) -> Decimal:
    return _normalize_decimal(
        value,
        field="unit_price",
        label="Unit price",
        allow_zero=True,
    )


def validate_inbound_receipt_items(items) -> list[dict]:
    if (
        items is None
        or isinstance(items, (str, bytes, Mapping))
        or not isinstance(items, Iterable)
    ):
        raise ValidationError({"items": "Items must be a list of receipt item rows."})
    rows = list(items)
    if not rows:
        raise ValidationError({"items": "At least one item is required."})

    normalized_items = []
    errors: dict[str, list[str]] = {}
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            errors.setdefault("items", []).append(
                f"Item {index} must be an object."
            )
            continue
        try:
            part = validate_inbound_receipt_item_part(row.get("part"))
            quantity = validate_inbound_receipt_quantity(row.get("quantity"))
            unit_price = validate_inbound_receipt_unit_price(row.get("unit_price"))
        except ValidationError as exc:
            for field, messages in exc.message_dict.items():
                if not isinstance(messages, list):
                    messages = [messages]
                errors.setdefault(field, []).extend(
                    f"Item {index}: {message}" for message in messages
                )
            continue
        normalized_items.append(
            {"part": part, "quantity": quantity, "unit_price": unit_price}
        )

    if errors:
        raise ValidationError(errors)
    return normalized_items


_ITEMS_UNSET = object()


class InboundReceiptService:
    """Service layer for validated inbound receipt header and line operations."""

    @classmethod
    def create_inbound_receipt(
        cls,
        *,
        supplier: str,
        warehouse,
        items=_ITEMS_UNSET,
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
            normalized_items = []
            if items is not _ITEMS_UNSET:
                normalized_items = validate_inbound_receipt_items(items)
            receipt = InboundReceipt(
                supplier=normalized_supplier,
                warehouse=warehouse,
                reference_document=normalized_reference,
                date=receipt_date,
                status=InboundReceipt.Status.DRAFT,
            )
            receipt.full_clean()
            receipt.save()
            for item_data in normalized_items:
                item = InboundReceiptItem(inbound_receipt=receipt, **item_data)
                item.full_clean()
                item.save()
        return receipt

    @classmethod
    def get_inbound_receipts(cls):
        """Return receipt headers with warehouses and line items."""
        return InboundReceipt.objects.select_related("warehouse").prefetch_related(
            "items__part"
        )
