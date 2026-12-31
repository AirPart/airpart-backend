from datetime import date, datetime

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from app.inventory.models import InboundReceipt, Warehouse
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


@pytest.mark.django_db
def test_create_inbound_receipt_trims_and_persists_draft(warehouse):
    receipt = InboundReceiptService.create_inbound_receipt(
        supplier="  Acme Air Parts  ",
        warehouse=warehouse,
        reference_document="  PO-1001  ",
    )

    assert receipt.pk is not None
    assert receipt.supplier == "Acme Air Parts"
    assert receipt.warehouse == warehouse
    assert receipt.reference_document == "PO-1001"
    assert receipt.date == timezone.localdate()
    assert receipt.status == InboundReceipt.Status.DRAFT
    assert list(InboundReceiptService.get_inbound_receipts()) == [receipt]

    explicit = InboundReceiptService.create_inbound_receipt(
        supplier="Other Supplier", warehouse=warehouse, date=date(2026, 12, 30)
    )
    assert explicit.reference_document == ""
    assert explicit.date == date(2026, 12, 30)
    assert explicit.status == InboundReceipt.Status.DRAFT


@pytest.mark.django_db
@pytest.mark.parametrize("supplier", ["", "   ", "x" * 256, None, 123])
def test_create_inbound_receipt_rejects_invalid_supplier(warehouse, supplier):
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier=supplier, warehouse=warehouse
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
    warehouse, kwargs, field
):
    with pytest.raises(ValidationError) as exc_info:
        InboundReceiptService.create_inbound_receipt(
            supplier="Acme", warehouse=warehouse, **kwargs
        )
    assert field in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()


@pytest.mark.django_db
def test_create_inbound_receipt_rejects_missing_or_inactive_warehouse(
    manager, warehouse
):
    draft = Warehouse(name="Draft", address="Depot", manager=manager)
    for invalid in (None, draft, warehouse):
        if invalid is warehouse:
            warehouse.is_active = False
            warehouse.save(update_fields=["is_active"])
        with pytest.raises(ValidationError) as exc_info:
            InboundReceiptService.create_inbound_receipt(
                supplier="Acme", warehouse=invalid
            )
        assert "warehouse" in exc_info.value.message_dict
    assert not InboundReceipt.objects.exists()
