"""Application service and helpers for the product category hierarchy."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from app.inventory.models import ProductCategory

_UNSET = object()


def validate_category_name(name: str) -> str:
    """Return a trimmed category name, rejecting blank or oversized names."""
    if not isinstance(name, str):
        raise ValidationError({"name": "Category name must be a string."})

    normalized = name.strip()
    if not normalized:
        raise ValidationError({"name": "Category name cannot be blank."})

    max_length = ProductCategory._meta.get_field("name").max_length
    if max_length is not None and len(normalized) > max_length:
        raise ValidationError(
            {"name": f"Category name must be at most {max_length} characters."}
        )
    return normalized


def validate_sibling_name(
    name: str,
    parent: ProductCategory | None,
    *,
    exclude_pk: int | None = None,
) -> None:
    """Reject a duplicate name among roots or children of the same parent."""
    if parent is not None and parent.pk is None:
        raise ValidationError(
            {"parent": "Parent category must exist before assignment."}
        )

    siblings = ProductCategory.objects.filter(name=name, parent=parent)
    if exclude_pk is not None:
        siblings = siblings.exclude(pk=exclude_pk)
    if siblings.exists():
        raise ValidationError(
            {"name": "A category with this name already exists at this level."}
        )


def would_create_parent_cycle(
    category: ProductCategory,
    parent: ProductCategory | None,
) -> bool:
    """Return whether assigning ``parent`` would create a category cycle."""
    if parent is None or category.pk is None:
        return False

    seen: set[int] = set()
    current = parent
    while current is not None:
        if current.pk == category.pk or current.pk in seen:
            return True
        seen.add(current.pk)
        if current.parent_id is None:
            break
        current = (
            ProductCategory.objects.filter(pk=current.parent_id)
            .only("pk", "parent_id")
            .first()
        )
    return False


def validate_parent_assignment(
    category: ProductCategory,
    parent: ProductCategory | None,
) -> None:
    """Validate parent existence, identity, and cycle-free reparenting."""
    if parent is None:
        return
    if not isinstance(parent, ProductCategory):
        raise ValidationError({"parent": "Parent must be a product category."})
    if parent.pk is None:
        raise ValidationError(
            {"parent": "Parent category must exist before assignment."}
        )
    if not ProductCategory.objects.filter(pk=parent.pk).exists():
        raise ValidationError(
            {"parent": "The selected parent category does not exist."}
        )
    if category.pk is not None and parent.pk == category.pk:
        raise ValidationError({"parent": "A category cannot be its own parent."})
    if would_create_parent_cycle(category, parent):
        raise ValidationError(
            {"parent": "A category cannot be moved under its descendant."}
        )


class CategoryHierarchyService:
    """Service layer for validated category hierarchy mutations and selectors."""

    @classmethod
    def create_category(
        cls,
        name: str,
        parent: ProductCategory | None = None,
    ) -> ProductCategory:
        category = ProductCategory(name=name)
        validate_parent_assignment(category, parent)
        category.parent = parent
        return cls._validate_and_save(category)

    @classmethod
    def update_category(
        cls,
        category: ProductCategory,
        *,
        name: str | None = None,
        parent: ProductCategory | None | object = _UNSET,
    ) -> ProductCategory:
        if not isinstance(category, ProductCategory) or category.pk is None:
            raise ValidationError(
                {"category": "Category must be a saved product category."}
            )

        previous_name = category.name
        previous_parent = category.parent
        previous_parent_id = category.parent_id
        try:
            if name is not None:
                category.name = name
            if parent is not _UNSET and parent is not None:
                if not isinstance(parent, ProductCategory):
                    raise ValidationError(
                        {"parent": "Parent must be a product category."}
                    )
                validate_parent_assignment(category, parent)
            if parent is not _UNSET:
                category.parent = parent
            return cls._validate_and_save(category)
        except ValidationError:
            category.name = previous_name
            category.parent_id = previous_parent_id
            category.parent = previous_parent
            raise

    @classmethod
    def reparent_category(
        cls,
        category: ProductCategory,
        parent: ProductCategory | None,
    ) -> ProductCategory:
        return cls.update_category(category, parent=parent)

    @classmethod
    def deactivate_category(cls, category: ProductCategory) -> ProductCategory:
        if not isinstance(category, ProductCategory) or category.pk is None:
            raise ValidationError(
                {"category": "Category must be a saved product category."}
            )
        if not category.is_active:
            return category

        category.is_active = False
        category.save(update_fields=["is_active", "updated_at"])
        return category

    @classmethod
    def get_active_categories(cls):
        """Return the active-category selector queryset in deterministic order."""
        return ProductCategory.objects.filter(is_active=True)

    @classmethod
    def _validate_and_save(cls, category: ProductCategory) -> ProductCategory:
        category.name = validate_category_name(category.name)
        validate_parent_assignment(category, category.parent)
        validate_sibling_name(category.name, category.parent, exclude_pk=category.pk)

        try:
            with transaction.atomic():
                category.full_clean()
                category.save()
        except IntegrityError as exc:
            raise ValidationError(
                {"name": "A category with this name already exists at this level."}
            ) from exc
        return category
