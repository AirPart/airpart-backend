from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from app.inventory.models import (
    InboundReceipt,
    InboundReceiptItem,
    Part,
    ProductCategory,
    UnitOfMeasure,
    Warehouse,
)


@pytest.fixture
def manager(db):
    return get_user_model().objects.create_user(
        username="inventory-manager",
        password="inventory-test-password",
    )


@pytest.mark.django_db
def test_warehouse_defaults_timestamps_and_manager(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )

    assert warehouse.is_active is True
    assert warehouse.created_at is not None
    assert warehouse.updated_at is not None
    assert warehouse.manager == manager
    assert list(manager.managed_warehouses.all()) == [warehouse]
    assert warehouse.__str__() == "Central Warehouse"


@pytest.mark.django_db
def test_warehouse_full_clean_requires_name_address_and_manager(manager):
    warehouse = Warehouse(name="", address="", manager=None)

    with pytest.raises(ValidationError) as exc_info:
        warehouse.full_clean()

    errors = exc_info.value.message_dict
    assert "name" in errors
    assert "address" in errors
    assert "manager" in errors


@pytest.mark.django_db
def test_warehouse_manager_delete_is_protected(manager):
    Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )

    with pytest.raises(ProtectedError):
        manager.delete()


@pytest.mark.django_db
def test_category_defaults_and_parent_child_relation():
    root = ProductCategory.objects.create(name="Avionics")
    child = ProductCategory.objects.create(name="Radios", parent=root)

    assert root.parent is None
    assert root.is_active is True
    assert root.created_at is not None
    assert root.updated_at is not None
    assert child.parent == root
    assert list(root.children.all()) == [child]
    assert root.__str__() == "Avionics"


@pytest.mark.django_db
def test_category_rejects_duplicate_sibling_names():
    root = ProductCategory.objects.create(name="Avionics")
    ProductCategory.objects.create(name="Radios", parent=root)

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProductCategory.objects.create(name="Radios", parent=root)


@pytest.mark.django_db
def test_category_rejects_duplicate_root_names():
    ProductCategory.objects.create(name="Avionics")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProductCategory.objects.create(name="Avionics")


@pytest.mark.django_db
def test_category_allows_same_name_under_different_parents():
    root_a = ProductCategory.objects.create(name="Avionics")
    root_b = ProductCategory.objects.create(name="Mechanical")
    child_a = ProductCategory.objects.create(name="Other", parent=root_a)
    child_b = ProductCategory.objects.create(name="Other", parent=root_b)

    assert child_a.name == child_b.name == "Other"


@pytest.mark.django_db
def test_category_rejects_self_parent_at_database_level():
    root = ProductCategory.objects.create(name="Avionics")
    root.parent = root

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            root.save()


@pytest.mark.django_db
def test_category_full_clean_rejects_duplicate_sibling_name():
    root = ProductCategory.objects.create(name="Avionics")
    ProductCategory.objects.create(name="Radios", parent=root)
    duplicate = ProductCategory(name="Radios", parent=root)

    with pytest.raises(ValidationError):
        duplicate.full_clean()


@pytest.mark.django_db
def test_category_full_clean_rejects_self_parent_and_descendant_cycle():
    root = ProductCategory.objects.create(name="Avionics")
    child = ProductCategory.objects.create(name="Radios", parent=root)
    grandchild = ProductCategory.objects.create(name="VHF", parent=child)

    root.parent = root
    with pytest.raises(ValidationError) as self_error:
        root.full_clean()
    assert "parent" in self_error.value.message_dict

    root.parent = grandchild
    with pytest.raises(ValidationError) as cycle_error:
        root.full_clean()
    assert "parent" in cycle_error.value.message_dict


@pytest.mark.django_db
def test_category_parent_delete_is_protected():
    root = ProductCategory.objects.create(name="Avionics")
    ProductCategory.objects.create(name="Radios", parent=root)

    with pytest.raises(ProtectedError):
        root.delete()


@pytest.mark.django_db
def test_deactivation_preserves_warehouse_and_category_rows(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )
    parent = ProductCategory.objects.create(name="Avionics")
    child = ProductCategory.objects.create(name="Radios", parent=parent)

    warehouse.is_active = False
    warehouse.save(update_fields=["is_active"])
    parent.is_active = False
    parent.save(update_fields=["is_active"])

    assert Warehouse.objects.get(pk=warehouse.pk).is_active is False
    assert ProductCategory.objects.get(pk=parent.pk).is_active is False
    assert ProductCategory.objects.get(pk=child.pk).parent == parent


@pytest.mark.django_db
def test_part_defaults_category_relation_and_timestamps():
    category = ProductCategory.objects.create(name="Avionics")
    part = Part.objects.create(
        name="VHF Radio",
        category=category,
        sku="RAD-001",
        barcode="8901234567890",
    )

    assert part.category == category
    assert list(category.parts.all()) == [part]
    assert part.primary_uom == UnitOfMeasure.PIECES
    assert part.is_active is True
    assert part.created_at is not None
    assert part.updated_at is not None
    assert part.__str__() == "VHF Radio"


@pytest.mark.django_db
def test_part_full_clean_rejects_missing_and_invalid_fields():
    part = Part(name="", sku="", barcode="", primary_uom="invalid")

    with pytest.raises(ValidationError) as exc_info:
        part.full_clean()

    errors = exc_info.value.message_dict
    assert "name" in errors
    assert "sku" in errors
    assert "barcode" in errors
    assert "primary_uom" in errors


@pytest.mark.django_db
def test_part_full_clean_accepts_supported_units():
    for value in UnitOfMeasure.values:
        part = Part(
            name=f"Part {value}",
            sku=f"SKU-{value}",
            barcode=f"BARCODE-{value}",
            primary_uom=value,
        )
        part.full_clean()


@pytest.mark.django_db
def test_part_rejects_duplicate_sku_and_barcode():
    Part.objects.create(name="First", sku="SKU-001", barcode="BAR-001")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Part.objects.create(name="Second", sku="SKU-001", barcode="BAR-002")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Part.objects.create(name="Second", sku="SKU-002", barcode="BAR-001")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Part.objects.create(name="Second", sku="sku-001", barcode="BAR-003")


@pytest.mark.django_db
def test_part_category_delete_is_protected():
    category = ProductCategory.objects.create(name="Avionics")
    Part.objects.create(
        name="VHF Radio",
        category=category,
        sku="RAD-001",
        barcode="8901234567890",
    )

    with pytest.raises(ProtectedError):
        category.delete()


@pytest.mark.django_db
def test_inbound_receipt_defaults_fields_and_timestamps(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )
    receipt = InboundReceipt.objects.create(
        supplier="Acme Air Parts",
        warehouse=warehouse,
        reference_document="PO-1001",
    )

    assert receipt.status == InboundReceipt.Status.DRAFT
    assert receipt.date == timezone.localdate()
    assert receipt.created_at is not None
    assert receipt.updated_at is not None
    assert receipt.warehouse == warehouse
    assert list(warehouse.inbound_receipts.all()) == [receipt]
    assert str(receipt) == f"PO-1001 ({receipt.date})"


@pytest.mark.django_db
def test_inbound_receipt_full_clean_requires_supplier_and_warehouse():
    receipt = InboundReceipt(supplier="", warehouse=None)

    with pytest.raises(ValidationError) as exc_info:
        receipt.full_clean()

    assert {"supplier", "warehouse"} <= set(exc_info.value.message_dict)


@pytest.mark.django_db
def test_inbound_receipt_warehouse_delete_is_protected(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )
    InboundReceipt.objects.create(supplier="Acme", warehouse=warehouse)

    with pytest.raises(ProtectedError):
        warehouse.delete()


@pytest.mark.django_db
def test_inbound_receipt_item_totals_and_relations(manager):
    warehouse = Warehouse.objects.create(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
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
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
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
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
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
def test_inventory_migrations_roll_back_and_reapply():
    def inventory_tables():
        return {
            table
            for table in connection.introspection.table_names()
            if table.startswith("inventory_")
        }

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0004_inboundreceiptitem")])
    assert inventory_tables() == {
        "inventory_inboundreceipt",
        "inventory_inboundreceiptitem",
        "inventory_part",
        "inventory_productcategory",
        "inventory_warehouse",
    }

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0003_inboundreceipt")])
    assert inventory_tables() == {
        "inventory_inboundreceipt",
        "inventory_part",
        "inventory_productcategory",
        "inventory_warehouse",
    }

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0002_part")])
    assert inventory_tables() == {
        "inventory_part",
        "inventory_productcategory",
        "inventory_warehouse",
    }

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0001_initial")])
    assert inventory_tables() == {
        "inventory_productcategory",
        "inventory_warehouse",
    }

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", None)])
    assert inventory_tables() == set()

    executor = MigrationExecutor(connection)
    executor.migrate([("inventory", "0004_inboundreceiptitem")])
    assert inventory_tables() == {
        "inventory_inboundreceipt",
        "inventory_inboundreceiptitem",
        "inventory_part",
        "inventory_productcategory",
        "inventory_warehouse",
    }
