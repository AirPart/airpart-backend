import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.query import QuerySet

from app.inventory.models import Part, ProductCategory
from app.inventory.services import PartService


@pytest.fixture
def category(db):
    return ProductCategory.objects.create(name="Avionics")


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", "   "),
        ("name", "x" * 256),
        ("name", None),
        ("name", 123),
        ("sku", ""),
        ("sku", "   "),
        ("sku", "x" * 65),
        ("sku", None),
        ("sku", 123),
        ("barcode", ""),
        ("barcode", "   "),
        ("barcode", "x" * 65),
        ("barcode", None),
        ("barcode", 123),
    ],
)
def test_create_part_rejects_invalid_required_text(field, value):
    values = {
        "name": "VHF Radio",
        "sku": "RAD-001",
        "barcode": "8901234567890",
    }
    values[field] = value

    with pytest.raises(ValidationError) as exc_info:
        PartService.create_part(**values)

    assert field in exc_info.value.message_dict
    assert Part.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("primary_uom", ["", "lbs", None, 123, "PCS"])
def test_create_part_rejects_unsupported_units_of_measure(primary_uom):
    with pytest.raises(ValidationError) as exc_info:
        PartService.create_part(
            name="Cable",
            sku="CAB-001",
            barcode="BAR-001",
            primary_uom=primary_uom,
        )

    assert "primary_uom" in exc_info.value.message_dict
    assert Part.objects.count() == 0


@pytest.mark.django_db
def test_create_part_validates_category():
    with pytest.raises(ValidationError) as unsaved_error:
        PartService.create_part(
            name="VHF Radio",
            sku="RAD-001",
            barcode="8901234567890",
            category=ProductCategory(name="Draft"),
        )
    assert "category" in unsaved_error.value.message_dict

    with pytest.raises(ValidationError) as type_error:
        PartService.create_part(
            name="VHF Radio",
            sku="RAD-001",
            barcode="8901234567890",
            category="Avionics",
        )
    assert "category" in type_error.value.message_dict

    deleted = ProductCategory.objects.create(name="Deleted")
    deleted_pk = deleted.pk
    ProductCategory.objects.filter(pk=deleted_pk).delete()
    with pytest.raises(ValidationError) as deleted_error:
        PartService.create_part(
            name="VHF Radio",
            sku="RAD-001",
            barcode="8901234567890",
            category=deleted,
        )
    assert "category" in deleted_error.value.message_dict
    assert Part.objects.count() == 0


@pytest.mark.django_db
def test_part_service_locks_part_and_category_rows(monkeypatch, category):
    original = QuerySet.select_for_update
    calls = []

    def tracking(self, *args, **kwargs):
        assert transaction.get_connection().in_atomic_block
        calls.append(self.model)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(QuerySet, "select_for_update", tracking)
    part = PartService.create_part(
        name="VHF Radio",
        sku="RAD-001",
        barcode="8901234567890",
        category=category,
    )
    assert calls == [ProductCategory]

    calls.clear()
    PartService.update_part(part, name="HF Radio", category=category)
    assert calls == [Part, ProductCategory]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("message", "error_field"),
    [
        ("UNIQUE constraint failed: inventory_part.sku", "sku"),
        ("UNIQUE constraint failed: index 'uniq_part_sku_ci'", "sku"),
        ("UNIQUE constraint failed: inventory_part.barcode", "barcode"),
        ("FOREIGN KEY constraint failed: inventory_part.category_id", "category"),
    ],
)
def test_part_service_maps_targeted_integrity_errors(
    monkeypatch,
    message,
    error_field,
):
    def fail_save(self, *args, **kwargs):
        raise IntegrityError(message)

    monkeypatch.setattr(Part, "save", fail_save)

    with pytest.raises(ValidationError) as exc_info:
        PartService.create_part(
            name="VHF Radio",
            sku="RAD-001",
            barcode="8901234567890",
        )

    assert error_field in exc_info.value.message_dict
    assert Part.objects.count() == 0


@pytest.mark.django_db
def test_part_service_preserves_unrelated_integrity_errors(monkeypatch):
    def fail_save(self, *args, **kwargs):
        raise IntegrityError("duplicate key violates unique constraint")

    monkeypatch.setattr(Part, "save", fail_save)

    with pytest.raises(IntegrityError, match="unique constraint"):
        PartService.create_part(
            name="VHF Radio",
            sku="RAD-001",
            barcode="8901234567890",
        )
