import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.query import QuerySet

from app.inventory.models import Part, ProductCategory, UnitOfMeasure
from app.inventory.services import PartService


@pytest.fixture
def category(db):
    return ProductCategory.objects.create(name="Avionics")


@pytest.fixture
def part(db, category):
    return PartService.create_part(
        name="VHF Radio",
        sku="RAD-001",
        barcode="8901234567890",
        category=category,
    )


@pytest.mark.django_db
def test_create_part_trims_fields_and_sets_defaults(category):
    part = PartService.create_part(
        name="  VHF Radio  ",
        sku="  RAD-001  ",
        barcode="  8901234567890  ",
        category=category,
    )

    assert part.pk is not None
    assert part.name == "VHF Radio"
    assert part.sku == "RAD-001"
    assert part.barcode == "8901234567890"
    assert part.primary_uom == UnitOfMeasure.PIECES
    assert part.category == category
    assert part.is_active is True
    assert part.created_at is not None
    assert part.updated_at is not None
    assert list(category.parts.all()) == [part]
    assert list(PartService.get_parts()) == [part]


@pytest.mark.django_db
@pytest.mark.parametrize("primary_uom", UnitOfMeasure.values)
def test_create_part_accepts_supported_units_of_measure(primary_uom):
    part = PartService.create_part(
        name="Cable",
        sku=f"SKU-{primary_uom}",
        barcode=f"BAR-{primary_uom}",
        primary_uom=primary_uom,
    )

    assert part.primary_uom == primary_uom
    assert part.category is None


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
@pytest.mark.parametrize("sku", ["RAD-001", "rad-001", "Rad-001"])
def test_create_part_rejects_duplicate_sku_case_insensitively(part, sku):
    with pytest.raises(ValidationError) as exc_info:
        PartService.create_part(
            name="Second Radio",
            sku=sku,
            barcode="8901234567891",
        )

    assert "sku" in exc_info.value.message_dict
    assert Part.objects.count() == 1


@pytest.mark.django_db
def test_create_part_rejects_duplicate_barcode(part):
    with pytest.raises(ValidationError) as exc_info:
        PartService.create_part(
            name="Second Radio",
            sku="RAD-002",
            barcode="8901234567890",
        )

    assert "barcode" in exc_info.value.message_dict
    assert Part.objects.count() == 1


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
def test_update_part_supports_partial_updates_with_trimmed_values(part, category):
    updated = PartService.update_part(
        part,
        name="  HF Radio  ",
        sku="  RAD-002  ",
        barcode="  8901234567891  ",
        primary_uom="meters",
    )

    assert updated is part
    assert updated.name == "HF Radio"
    assert updated.sku == "RAD-002"
    assert updated.barcode == "8901234567891"
    assert updated.primary_uom == UnitOfMeasure.METERS
    assert updated.category == category


@pytest.mark.django_db
def test_update_part_can_assign_and_clear_category(part):
    replacement = ProductCategory.objects.create(name="Ground")

    updated = PartService.update_part(part, category=replacement)
    assert updated.category == replacement

    cleared = PartService.update_part(updated, category=None)
    assert cleared.category is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("overrides", "error_field"),
    [
        ({"name": "   "}, "name"),
        ({"sku": "x" * 65}, "sku"),
        ({"barcode": ""}, "barcode"),
        ({"primary_uom": "lbs"}, "primary_uom"),
    ],
)
def test_update_part_rejects_invalid_values_and_restores_state(
    part,
    overrides,
    error_field,
):
    with pytest.raises(ValidationError) as exc_info:
        PartService.update_part(part, **overrides)

    assert error_field in exc_info.value.message_dict

    part.refresh_from_db()
    assert part.name == "VHF Radio"
    assert part.sku == "RAD-001"
    assert part.barcode == "8901234567890"
    assert part.primary_uom == UnitOfMeasure.PIECES


@pytest.mark.django_db
def test_update_part_rejects_duplicate_sku_and_barcode(part):
    PartService.create_part(
        name="Second Radio",
        sku="RAD-002",
        barcode="8901234567891",
    )

    with pytest.raises(ValidationError) as sku_error:
        PartService.update_part(part, sku="rad-002")
    assert "sku" in sku_error.value.message_dict

    with pytest.raises(ValidationError) as barcode_error:
        PartService.update_part(part, barcode="8901234567891")
    assert "barcode" in barcode_error.value.message_dict

    part.refresh_from_db()
    assert part.sku == "RAD-001"
    assert part.barcode == "8901234567890"


@pytest.mark.django_db
def test_update_part_rejects_unsaved_or_deleted_part(part):
    draft = Part(name="Draft", sku="DRAFT-1", barcode="DRAFT-BAR")
    with pytest.raises(ValidationError) as draft_error:
        PartService.update_part(draft, name="Updated")
    assert "part" in draft_error.value.message_dict

    Part.objects.filter(pk=part.pk).delete()
    with pytest.raises(ValidationError) as deleted_error:
        PartService.update_part(part, name="Updated")
    assert "part" in deleted_error.value.message_dict


@pytest.mark.django_db
def test_update_part_preserves_unrelated_concurrent_field_changes(part):
    stale_instance = Part.objects.get(pk=part.pk)
    Part.objects.filter(pk=part.pk).update(barcode="CONCURRENT-BAR")

    updated = PartService.update_part(stale_instance, name="HF Radio")

    assert updated is stale_instance
    assert updated.name == "HF Radio"
    assert updated.barcode == "CONCURRENT-BAR"
    stored = Part.objects.get(pk=part.pk)
    assert stored.name == "HF Radio"
    assert stored.barcode == "CONCURRENT-BAR"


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


@pytest.mark.django_db
def test_get_parts_orders_rows_and_filters_active_only():
    beta = PartService.create_part(
        name="Beta",
        sku="BETA-1",
        barcode="BAR-BETA",
    )
    alpha = PartService.create_part(
        name="Alpha",
        sku="ALPHA-1",
        barcode="BAR-ALPHA",
    )
    gamma = PartService.create_part(
        name="Gamma",
        sku="GAMMA-1",
        barcode="BAR-GAMMA",
    )
    Part.objects.filter(pk=alpha.pk).update(is_active=False)

    assert list(PartService.get_parts().values_list("pk", flat=True)) == [
        alpha.pk,
        beta.pk,
        gamma.pk,
    ]
    assert list(
        PartService.get_parts(active_only=True).values_list("pk", flat=True)
    ) == [beta.pk, gamma.pk]
