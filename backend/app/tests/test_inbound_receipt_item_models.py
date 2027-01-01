from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models.deletion import ProtectedError

from app.inventory.models import InboundReceipt, InboundReceiptItem, Part, Warehouse


@pytest.fixture
def manager(db):
    return get_user_model().objects.create_user(
        username="receipt-item-manager", password="receipt-item-password"
    )


@pytest.mark.django_db
def test_inbound_receipt_item_totals_and_relations(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse", address="Tehran Airport", manager=manager
    )
    part = Part.objects.create(name="Brake Pad", sku="BP-01", barcode="BP-0001")
    receipt = InboundReceipt.objects.create(supplier="Acme", warehouse=warehouse)
    first = InboundReceiptItem.objects.create(
        inbound_receipt=receipt,
        part=part,
        quantity=Decimal("2.500"),
        unit_price=Decimal("10.25"),
    )
    second = InboundReceiptItem.objects.create(
        inbound_receipt=receipt,
        part=part,
        quantity=Decimal("1.250"),
        unit_price=Decimal("4.10"),
    )

    assert list(receipt.items.all()) == [first, second]
    assert first.line_total == Decimal("25.63")
    assert second.line_total == Decimal("5.13")
    assert receipt.total == Decimal("30.76")
    assert str(first) == f"{part.pk} x 2.500"


@pytest.mark.django_db
def test_inbound_receipt_item_full_clean_enforces_numeric_constraints(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse", address="Tehran Airport", manager=manager
    )
    part = Part.objects.create(name="Brake Pad", sku="BP-02", barcode="BP-0002")
    receipt = InboundReceipt.objects.create(supplier="Acme", warehouse=warehouse)
    item = InboundReceiptItem(
        inbound_receipt=receipt,
        part=part,
        quantity=Decimal("0"),
        unit_price=Decimal("-1.00"),
    )

    with pytest.raises(ValidationError) as exc_info:
        item.full_clean()

    assert exc_info.value.message_dict["__all__"]


@pytest.mark.django_db
def test_inbound_receipt_item_protects_part_and_cascades_on_receipt_delete(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse", address="Tehran Airport", manager=manager
    )
    part = Part.objects.create(name="Brake Pad", sku="BP-03", barcode="BP-0003")
    receipt = InboundReceipt.objects.create(supplier="Acme", warehouse=warehouse)
    item = InboundReceiptItem.objects.create(
        inbound_receipt=receipt,
        part=part,
        quantity=Decimal("1.000"),
        unit_price=Decimal("10.00"),
    )

    with pytest.raises(ProtectedError):
        part.delete()

    receipt.delete()
    assert not InboundReceiptItem.objects.filter(pk=item.pk).exists()


@pytest.mark.django_db(transaction=True)
def test_inbound_receipt_item_migration_rolls_back_and_reapplies():
    def has_item_table():
        return "inventory_inboundreceiptitem" in connection.introspection.table_names()

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0004_inboundreceiptitem")])
    assert has_item_table()

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0003_inboundreceipt")])
    assert not has_item_table()

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0004_inboundreceiptitem")])
    assert has_item_table()
