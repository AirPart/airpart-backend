"""Application service and helpers for inventory part master data."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from app.inventory.models import Part, ProductCategory, UnitOfMeasure

_UNSET = object()

_DUPLICATE_SKU_MESSAGE = "A part with this SKU already exists."
_DUPLICATE_BARCODE_MESSAGE = "A part with this barcode already exists."
_MISSING_CATEGORY_MESSAGE = "The selected category does not exist."


def _validate_text_field(
    value: str,
    *,
    field: str,
    label: str,
    max_length: int,
) -> str:
    if not isinstance(value, str):
        raise ValidationError({field: f"{label} must be a string."})

    normalized = value.strip()
    if not normalized:
        raise ValidationError({field: f"{label} cannot be blank."})
    if len(normalized) > max_length:
        raise ValidationError(
            {field: f"{label} must be at most {max_length} characters."}
        )
    return normalized


def validate_part_name(name: str) -> str:
    """Return a trimmed part name, rejecting blank or oversized names."""
    return _validate_text_field(
        name,
        field="name",
        label="Part name",
        max_length=Part._meta.get_field("name").max_length,
    )


def validate_part_sku(sku: str) -> str:
    """Return a trimmed SKU, rejecting blank or oversized values."""
    return _validate_text_field(
        sku,
        field="sku",
        label="SKU",
        max_length=Part._meta.get_field("sku").max_length,
    )


def validate_part_barcode(barcode: str) -> str:
    """Return a trimmed barcode, rejecting blank or oversized values."""
    return _validate_text_field(
        barcode,
        field="barcode",
        label="Barcode",
        max_length=Part._meta.get_field("barcode").max_length,
    )


def validate_part_primary_uom(primary_uom: str) -> str:
    """Return a supported unit of measure, rejecting unsupported values."""
    if not isinstance(primary_uom, str):
        raise ValidationError(
            {"primary_uom": "Primary unit of measure must be a string."}
        )

    normalized = primary_uom.strip()
    if normalized not in UnitOfMeasure.values:
        supported = ", ".join(UnitOfMeasure.values)
        raise ValidationError(
            {
                "primary_uom": (
                    f"Unsupported unit of measure. Choose one of: {supported}."
                )
            }
        )
    return normalized


def validate_part_category(category, *, lock: bool = False) -> None:
    """Validate that a category reference is a saved, existing category."""
    if category is None:
        return
    if not isinstance(category, ProductCategory):
        raise ValidationError(
            {"category": "Category must be a product category."}
        )
    if category.pk is None:
        raise ValidationError(
            {"category": "Category must exist before assignment."}
        )

    queryset = ProductCategory.objects.filter(pk=category.pk)
    if lock:
        queryset = queryset.select_for_update()
    if not queryset.exists():
        raise ValidationError({"category": _MISSING_CATEGORY_MESSAGE})


def validate_unique_part_sku(sku: str, *, exclude_pk: int | None = None) -> None:
    """Reject a case-insensitive duplicate SKU outside the current row."""
    matches = Part.objects.filter(sku__iexact=sku)
    if exclude_pk is not None:
        matches = matches.exclude(pk=exclude_pk)
    if matches.exists():
        raise ValidationError({"sku": _DUPLICATE_SKU_MESSAGE})


def validate_unique_part_barcode(
    barcode: str,
    *,
    exclude_pk: int | None = None,
) -> None:
    """Reject a duplicate barcode outside the current row."""
    matches = Part.objects.filter(barcode=barcode)
    if exclude_pk is not None:
        matches = matches.exclude(pk=exclude_pk)
    if matches.exists():
        raise ValidationError({"barcode": _DUPLICATE_BARCODE_MESSAGE})


def _part_integrity_error_field(exc: IntegrityError) -> str | None:
    cause = exc.__cause__
    constraint = getattr(getattr(cause, "diag", None), "constraint_name", "") or ""
    detail = f"{constraint} {exc} {cause}".lower()
    if "uniq_part_sku_ci" in detail or "inventory_part.sku" in detail:
        return "sku"
    if "barcode" in detail:
        return "barcode"
    if "category" in detail:
        return "category"
    return None


class PartService:
    """Service layer for validated part master mutations and selectors."""

    @classmethod
    def create_part(
        cls,
        name: str,
        sku: str,
        barcode: str,
        primary_uom: str = UnitOfMeasure.PIECES,
        category: ProductCategory | None = None,
    ) -> Part:
        with transaction.atomic():
            validate_part_category(category, lock=True)
            part = Part(
                name=name,
                sku=sku,
                barcode=barcode,
                primary_uom=primary_uom,
                category=category,
            )
            return cls._validate_and_save(part)

    @classmethod
    def update_part(
        cls,
        part: Part,
        *,
        name: str | None = None,
        sku: str | None = None,
        barcode: str | None = None,
        primary_uom: str | None = None,
        category: ProductCategory | None | object = _UNSET,
    ) -> Part:
        if not isinstance(part, Part) or part.pk is None:
            raise ValidationError({"part": "Part must be a saved part."})

        with transaction.atomic():
            current = (
                Part.objects.select_for_update().filter(pk=part.pk).first()
            )
            if current is None:
                raise ValidationError({"part": "The selected part does not exist."})

            if category is not _UNSET:
                if category is not None:
                    validate_part_category(category, lock=True)
                current.category = category
            if name is not None:
                current.name = name
            if sku is not None:
                current.sku = sku
            if barcode is not None:
                current.barcode = barcode
            if primary_uom is not None:
                current.primary_uom = primary_uom
            cls._validate_and_save(current)

        part.refresh_from_db()
        return part

    @classmethod
    def get_parts(cls, *, active_only: bool = False):
        """Return part rows in deterministic order, optionally active only."""
        queryset = Part.objects.select_related("category")
        if active_only:
            queryset = queryset.filter(is_active=True)
        return queryset

    @classmethod
    def _validate_and_save(cls, part: Part) -> Part:
        part.name = validate_part_name(part.name)
        part.sku = validate_part_sku(part.sku)
        part.barcode = validate_part_barcode(part.barcode)
        part.primary_uom = validate_part_primary_uom(part.primary_uom)
        validate_part_category(part.category)
        validate_unique_part_sku(part.sku, exclude_pk=part.pk)
        validate_unique_part_barcode(part.barcode, exclude_pk=part.pk)

        try:
            with transaction.atomic():
                part.full_clean()
                part.save()
        except IntegrityError as exc:
            field = _part_integrity_error_field(exc)
            if field == "sku":
                raise ValidationError({"sku": _DUPLICATE_SKU_MESSAGE}) from exc
            if field == "barcode":
                raise ValidationError(
                    {"barcode": _DUPLICATE_BARCODE_MESSAGE}
                ) from exc
            if field == "category":
                raise ValidationError({"category": _MISSING_CATEGORY_MESSAGE}) from exc
            raise
        return part
