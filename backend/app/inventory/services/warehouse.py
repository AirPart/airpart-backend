"""Application service and helpers for warehouse lifecycle management."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from app.inventory.models import Warehouse

_UNSET = object()


def validate_warehouse_name(name: str) -> str:
    """Return a trimmed warehouse name, rejecting blank or oversized names."""
    if not isinstance(name, str):
        raise ValidationError({"name": "Warehouse name must be a string."})

    normalized = name.strip()
    if not normalized:
        raise ValidationError({"name": "Warehouse name cannot be blank."})

    max_length = Warehouse._meta.get_field("name").max_length
    if max_length is not None and len(normalized) > max_length:
        raise ValidationError(
            {"name": f"Warehouse name must be at most {max_length} characters."}
        )
    return normalized


def validate_warehouse_address(address: str) -> str:
    """Return a trimmed warehouse address, rejecting blank addresses."""
    if not isinstance(address, str):
        raise ValidationError({"address": "Warehouse address must be a string."})

    normalized = address.strip()
    if not normalized:
        raise ValidationError({"address": "Warehouse address cannot be blank."})

    max_length = Warehouse._meta.get_field("address").max_length
    if max_length is not None and len(normalized) > max_length:
        raise ValidationError(
            {"address": f"Warehouse address must be at most {max_length} characters."}
        )
    return normalized


def validate_warehouse_manager(manager) -> None:
    """Validate that the manager is a saved, existing, active user."""
    if manager is None:
        raise ValidationError({"manager": "Manager is required."})

    user_model = get_user_model()
    if not isinstance(manager, user_model):
        raise ValidationError({"manager": "Manager must be a user."})
    if manager.pk is None:
        raise ValidationError({"manager": "Manager must be a saved user."})

    is_active = (
        user_model.objects.filter(pk=manager.pk)
        .values_list("is_active", flat=True)
        .first()
    )
    if is_active is None:
        raise ValidationError({"manager": "The selected manager does not exist."})
    if not is_active:
        raise ValidationError({"manager": "Warehouse manager must be active."})


def validate_warehouse_active(warehouse: Warehouse) -> Warehouse:
    """Ensure a saved warehouse is active for new operations or assignments."""
    if not isinstance(warehouse, Warehouse) or warehouse.pk is None:
        raise ValidationError({"warehouse": "Warehouse must be a saved warehouse."})

    is_active = (
        Warehouse.objects.filter(pk=warehouse.pk)
        .values_list("is_active", flat=True)
        .first()
    )
    if is_active is None:
        raise ValidationError({"warehouse": "The selected warehouse does not exist."})
    if not is_active or not warehouse.is_active:
        raise ValidationError(
            {
                "warehouse": (
                    "Inactive warehouses cannot be used for new operations "
                    "or assignments."
                )
            }
        )
    return warehouse


class WarehouseService:
    """Service layer for validated warehouse lifecycle mutations and selectors."""

    @classmethod
    def create_warehouse(cls, name: str, address: str, manager) -> Warehouse:
        validate_warehouse_manager(manager)
        warehouse = Warehouse(name=name, address=address, manager=manager)
        return cls._validate_and_save(warehouse)

    @classmethod
    def update_warehouse(
        cls,
        warehouse: Warehouse,
        *,
        name: str | None = None,
        address: str | None = None,
        manager: object = _UNSET,
    ) -> Warehouse:
        if not isinstance(warehouse, Warehouse) or warehouse.pk is None:
            raise ValidationError(
                {"warehouse": "Warehouse must be a saved warehouse."}
            )

        with transaction.atomic():
            current = (
                Warehouse.objects.select_for_update()
                .only("pk", "is_active")
                .filter(pk=warehouse.pk)
                .first()
            )
            if current is None:
                raise ValidationError(
                    {"warehouse": "The selected warehouse does not exist."}
                )
            if not current.is_active or not warehouse.is_active:
                raise ValidationError(
                    {
                        "warehouse": (
                            "Inactive warehouses cannot be used for new operations "
                            "or assignments."
                        )
                    }
                )

            previous_name = warehouse.name
            previous_address = warehouse.address
            previous_manager = warehouse.manager
            previous_manager_id = warehouse.manager_id
            try:
                if manager is not _UNSET:
                    validate_warehouse_manager(manager)
                if name is not None:
                    warehouse.name = name
                if address is not None:
                    warehouse.address = address
                if manager is not _UNSET:
                    warehouse.manager = manager
                return cls._validate_and_save(warehouse)
            except ValidationError:
                warehouse.name = previous_name
                warehouse.address = previous_address
                warehouse.manager_id = previous_manager_id
                warehouse.manager = previous_manager
                raise

    @classmethod
    def deactivate_warehouse(cls, warehouse: Warehouse) -> Warehouse:
        if not isinstance(warehouse, Warehouse) or warehouse.pk is None:
            raise ValidationError(
                {"warehouse": "Warehouse must be a saved warehouse."}
            )

        with transaction.atomic():
            current = (
                Warehouse.objects.select_for_update()
                .only("pk", "is_active")
                .filter(pk=warehouse.pk)
                .first()
            )
            if current is None:
                raise ValidationError(
                    {"warehouse": "The selected warehouse does not exist."}
                )
            if not current.is_active:
                warehouse.is_active = False
                return warehouse

            warehouse.is_active = False
            warehouse.save(update_fields=["is_active", "updated_at"])
        return warehouse

    @classmethod
    def get_active_warehouses(cls):
        """Return the active-warehouse selector queryset in deterministic order."""
        return Warehouse.objects.filter(is_active=True)

    @classmethod
    def _validate_and_save(cls, warehouse: Warehouse) -> Warehouse:
        warehouse.name = validate_warehouse_name(warehouse.name)
        warehouse.address = validate_warehouse_address(warehouse.address)

        with transaction.atomic():
            warehouse.full_clean()
            warehouse.save()
        return warehouse
