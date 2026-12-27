"""Application service and helpers for warehouse lifecycle management."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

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


def validate_warehouse_manager(manager, *, lock: bool = False) -> None:
    """Validate the manager, optionally locking its row inside a transaction."""
    if manager is None:
        raise ValidationError({"manager": "Manager is required."})

    user_model = get_user_model()
    if not isinstance(manager, user_model):
        raise ValidationError({"manager": "Manager must be a user."})
    if manager.pk is None:
        raise ValidationError({"manager": "Manager must be a saved user."})

    queryset = user_model.objects.filter(pk=manager.pk)
    if lock:
        queryset = queryset.select_for_update()
    is_active = queryset.values_list("is_active", flat=True).first()
    if is_active is None:
        raise ValidationError({"manager": "The selected manager does not exist."})
    if not is_active:
        raise ValidationError({"manager": "Warehouse manager must be active."})


def _is_manager_integrity_error(exc: IntegrityError) -> bool:
    cause = exc.__cause__
    constraint = getattr(getattr(cause, "diag", None), "constraint_name", "") or ""
    return "manager" in f"{constraint} {exc} {cause}".lower()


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
        with transaction.atomic():
            validate_warehouse_manager(manager, lock=True)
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

            if manager is not _UNSET:
                validate_warehouse_manager(manager, lock=True)
                current.manager = manager
            if name is not None:
                current.name = name
            if address is not None:
                current.address = address
            cls._validate_and_save(current)
        warehouse.refresh_from_db()
        return warehouse

    @classmethod
    def deactivate_warehouse(cls, warehouse: Warehouse) -> Warehouse:
        if not isinstance(warehouse, Warehouse) or warehouse.pk is None:
            raise ValidationError(
                {"warehouse": "Warehouse must be a saved warehouse."}
            )

        with transaction.atomic():
            current = (
                Warehouse.objects.select_for_update()
                .filter(pk=warehouse.pk)
                .first()
            )
            if current is None:
                raise ValidationError(
                    {"warehouse": "The selected warehouse does not exist."}
                )
            if current.is_active:
                current.is_active = False
                current.save(update_fields=["is_active", "updated_at"])
        warehouse.refresh_from_db()
        return warehouse

    @classmethod
    def get_active_warehouses(cls):
        """Return the active-warehouse selector queryset in deterministic order."""
        return Warehouse.objects.filter(is_active=True)

    @classmethod
    def _validate_and_save(cls, warehouse: Warehouse) -> Warehouse:
        warehouse.name = validate_warehouse_name(warehouse.name)
        warehouse.address = validate_warehouse_address(warehouse.address)

        try:
            with transaction.atomic():
                warehouse.full_clean()
                warehouse.save()
        except IntegrityError as exc:
            if _is_manager_integrity_error(exc):
                raise ValidationError(
                    {"manager": "The selected manager does not exist."}
                ) from exc
            raise
        return warehouse
