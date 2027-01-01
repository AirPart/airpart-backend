from datetime import date, datetime
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from app.inventory.models import (
    InboundReceipt,
    InboundReceiptItem,
    Part,
    Warehouse,
)
from app.inventory.services import InboundReceiptService


@pytest.fixture
def manager(db):
    return get_user_model().objects.create_user(
        username="receipt-manager", password="receipt-test-password"
    )


@pytest.fixture
def warehouse(manager):
    return Warehouse.objects.create(
        name="Central Warehouse", address="Tehran Airport", manager=manager
    )


@pytest.fixture
def part(db):
    return Part.objects.create(name="Brake Pad", sku="BP-01", barcode="BP-0001")


def _items(part, *rows):
    return [
        {"part": part, "quantity": quantity, "unit_price": unit_price}
        for quantity, unit_price in rows
    ]


def _valid_items(part):
    return _items(part, (Decimal("2.000"), Decimal("10.00")))


@pytest.mark.django_db
def test_create_inbound_receipt_trims_and_persists_draft_with_items(
    warehouse, part
):
    receipt = InboundReceiptService.create_inbound_receipt(
        supplier="  Acme Air Parts  ",
        warehouse=warehouse,
        reference_document="  PO-1001  ",
        items=_items(
            part,
            (Decimal("2.500"), Decimal("10.25")),
            (Decimal("1.000"), Decimal("3.00")),
        ),
    )

    assert receipt.pk is not None
    assert receipt.supplier == "Acme Air Parts"
    assert receipt.warehouse == warehouse
    assert receipt.reference_document == "PO-1001"
    assert receipt.date == timezone.localdate()
    assert receipt.status == InboundReceipt.Status.DRAFT
    assert receipt.total == Decimal("28.63")
    items = list(receipt.items.all())
    assert [item.line_total for item in items] == [Decimal("25.63"), Decimal("3.00")]
    assert list(InboundReceiptService.get_inbound_receipts()) == [receipt]

    explicit = InboundReceiptService.create_inbound_receipt(
        supplier="Other Supplier",
        warehouse=warehouse,
        items=_valid_items(part),
        date=date(2026, 12, 30),
    )
    assert explicit.reference_document == ""
    assert explicit.date == date(2026, 12, 30)
    assert explicit.status == InboundReceipt.Status.DRAFT


@pytest.mark.django_db
@pytest.mark.parametrize("supplier", ["", "   ", "x" * 256, None, 123])
def test_create_inbound_receipt_rejects_invalid_supplier(
    warehouse, part, supplier
):
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier=supplier, warehouse=warehouse, items=_valid_items(part)
        )
    assert "supplier" in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("kwargs", "field"),
    [
        ({"reference_document": None}, "reference_document"),
        ({"reference_document": 123}, "reference_document"),
        ({"reference_document": "x" * 256}, "reference_document"),
        ({"date": datetime(2026, 12, 31, 10, 30)}, "date"),
        ({"date": "2026-12-31"}, "date"),
    ],
)
def test_create_inbound_receipt_rejects_invalid_header_values(
    warehouse, part, kwargs, field
):
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme",
            warehouse=warehouse,
            items=_valid_items(part),
            **kwargs,
        )
    assert field in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()


@pytest.mark.django_db
def test_create_inbound_receipt_rejects_missing_or_inactive_warehouse(
    manager, warehouse, part
):
    draft = Warehouse(name="Draft", address="Depot", manager=manager)
    for invalid in (None, draft, warehouse):
        if invalid is warehouse:
            warehouse.is_active = False
            warehouse.save(update_fields=["is_active"])
        with pytest.raises(ValidationError) as exc_info:
            InboundReceiptService.create_inbound_receipt(
                supplier="Acme", warehouse=invalid, items=_valid_items(part)
            )
        assert "warehouse" in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("items", [None, [], "not-a-list", {"part": 1}, [1]])
def test_create_inbound_receipt_rejects_invalid_items_collection(
    warehouse, part, items
):
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme", warehouse=warehouse, items=items
        )
    assert "items" in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("row", "field"),
    [
        ({"quantity": Decimal("1"), "unit_price": Decimal("1")}, "part"),
        ({"part": None, "quantity": Decimal("1"), "unit_price": Decimal("1")}, "part"),
        (
            {"part": "not-a-part", "quantity": Decimal("1"), "unit_price": Decimal("1")},
            "part",
        ),
        (
            {"part": "__PART__", "quantity": Decimal("0"), "unit_price": Decimal("1")},
            "quantity",
        ),
        (
            {"part": "__PART__", "quantity": Decimal("-1"), "unit_price": Decimal("1")},
            "quantity",
        ),
        (
            {"part": "__PART__", "quantity": "abc", "unit_price": Decimal("1")},
            "quantity",
        ),
        (
            {"part": "__PART__", "quantity": Decimal("1"), "unit_price": Decimal("-1")},
            "unit_price",
        ),
        (
            {"part": "__PART__", "quantity": Decimal("1"), "unit_price": None},
            "unit_price",
        ),
        (
            {"part": "__PART__", "quantity": Decimal("1"), "unit_price": "abc"},
            "unit_price",
        ),
    ],
)
def test_create_inbound_receipt_rejects_invalid_item_rows(
    warehouse, part, row, field
):
    row = {key: part if value == "__PART__" else value for key, value in row.items()}
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme", warehouse=warehouse, items=[row]
        )
    assert field in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()
    assert not InboundReceiptItem.objects.exists()


@pytest.mark.django_db
def test_create_inbound_receipt_rejects_inactive_and_unsaved_parts(
    warehouse, part
):
    part.is_active = False
    part.save(update_fields=["is_active"])
    with pytest.raises(ValidationError) as inactive:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme",
            warehouse=warehouse,
            items=[{"part": part, "quantity": "1", "unit_price": "1"}],
        )
    assert "part" in inactive.value.message_dict

    unsaved = Part(name="Unsaved", sku="BP-02", barcode="BP-0002")
    with pytest.raises(ValidationError) as unsaved_error:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme",
            warehouse=warehouse,
            items=[{"part": unsaved, "quantity": "1", "unit_price": "1"}],
        )
    assert "part" in unsaved_error.value.message_dict


@pytest.mark.django_db
def test_create_inbound_receipt_rolls_back_when_a_later_item_is_invalid(
    warehouse, part
):
    items = _items(
        part,
        (Decimal("1.000"), Decimal("10.00")),
        (Decimal("1.000"), Decimal("-1.00")),
    )
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme", warehouse=warehouse, items=items
        )
    assert "unit_price" in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()
    assert not InboundReceiptItem.objects.exists()
