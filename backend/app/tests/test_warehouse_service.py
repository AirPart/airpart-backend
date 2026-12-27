import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.query import QuerySet

from app.inventory.models import Warehouse
from app.inventory.services import (
    WarehouseService,
    validate_warehouse_active,
)


@pytest.fixture
def manager(db):
    return get_user_model().objects.create_user(
        username="warehouse-manager",
        password="warehouse-test-password",
    )


@pytest.fixture
def warehouse(manager):
    return WarehouseService.create_warehouse(
        name="Central Warehouse",
        address="Tehran Airport",
        manager=manager,
    )


@pytest.mark.django_db
def test_create_warehouse_trims_fields_and_sets_defaults(manager):
    warehouse = WarehouseService.create_warehouse(
        name="  Central Warehouse  ",
        address="  Tehran Airport  ",
        manager=manager,
    )

    assert warehouse.pk is not None
    assert warehouse.name == "Central Warehouse"
    assert warehouse.address == "Tehran Airport"
    assert warehouse.manager == manager
    assert warehouse.is_active is True
    assert warehouse.created_at is not None
    assert warehouse.updated_at is not None
    assert list(manager.managed_warehouses.all()) == [warehouse]


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["", "   ", "x" * 256, None, 123])
def test_create_warehouse_rejects_invalid_names(manager, name):
    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.create_warehouse(name, "Tehran Airport", manager)

    assert "name" in exc_info.value.message_dict
    assert Warehouse.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("address", ["", "   ", None, 123])
def test_create_warehouse_rejects_invalid_addresses(manager, address):
    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.create_warehouse("Central Warehouse", address, manager)

    assert "address" in exc_info.value.message_dict
    assert Warehouse.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("manager_value", [None, "not-a-user", object()])
def test_create_warehouse_rejects_missing_or_invalid_manager(manager_value):
    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.create_warehouse(
            "Central Warehouse", "Tehran Airport", manager_value
        )

    assert "manager" in exc_info.value.message_dict
    assert Warehouse.objects.count() == 0


@pytest.mark.django_db
def test_create_warehouse_rejects_unsaved_and_deleted_manager():
    user_model = get_user_model()
    unsaved_manager = user_model(username="unsaved-manager")

    with pytest.raises(ValidationError) as unsaved_error:
        WarehouseService.create_warehouse(
            "Central Warehouse", "Tehran Airport", unsaved_manager
        )
    assert "manager" in unsaved_error.value.message_dict

    deleted_manager = user_model.objects.create_user(
        username="deleted-manager",
        password="warehouse-test-password",
    )
    deleted_pk = deleted_manager.pk
    user_model.objects.filter(pk=deleted_pk).delete()

    with pytest.raises(ValidationError) as deleted_error:
        WarehouseService.create_warehouse(
            "Central Warehouse", "Tehran Airport", deleted_manager
        )
    assert "manager" in deleted_error.value.message_dict
    assert Warehouse.objects.count() == 0


@pytest.mark.django_db
def test_create_warehouse_rejects_inactive_manager_even_if_stale_object_is_active():
    inactive_manager = get_user_model().objects.create_user(
        username="inactive-manager",
        password="warehouse-test-password",
        is_active=False,
    )
    inactive_manager.is_active = True

    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.create_warehouse(
            "Central Warehouse", "Tehran Airport", inactive_manager
        )

    assert "manager" in exc_info.value.message_dict
    assert Warehouse.objects.count() == 0


@pytest.mark.django_db
def test_update_warehouse_supports_partial_updates_and_manager_reassignment(
    warehouse,
    manager,
):
    new_manager = get_user_model().objects.create_user(
        username="new-warehouse-manager",
        password="warehouse-test-password",
    )

    renamed = WarehouseService.update_warehouse(warehouse, name="  North Hub  ")
    assert renamed.pk == warehouse.pk
    assert renamed.name == "North Hub"
    assert renamed.address == "Tehran Airport"
    assert renamed.manager == manager

    updated = WarehouseService.update_warehouse(
        renamed,
        address="  Karaj Depot  ",
        manager=new_manager,
    )
    assert updated.pk == warehouse.pk
    assert updated.name == "North Hub"
    assert updated.address == "Karaj Depot"
    assert updated.manager == new_manager
    assert updated.is_active is True


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("overrides", "error_field"),
    [
        ({"name": ""}, "name"),
        ({"name": "x" * 256}, "name"),
        ({"address": "   "}, "address"),
    ],
)
def test_update_warehouse_rejects_invalid_values_and_restores_state(
    warehouse,
    manager,
    overrides,
    error_field,
):
    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.update_warehouse(warehouse, **overrides)

    assert error_field in exc_info.value.message_dict

    warehouse.refresh_from_db()
    assert warehouse.name == "Central Warehouse"
    assert warehouse.address == "Tehran Airport"
    assert warehouse.manager == manager


@pytest.mark.django_db
def test_update_warehouse_rejects_inactive_manager_and_restores_state(warehouse, manager):
    inactive_manager = get_user_model().objects.create_user(
        username="inactive-update-manager",
        password="warehouse-test-password",
        is_active=False,
    )

    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.update_warehouse(warehouse, manager=inactive_manager)

    assert "manager" in exc_info.value.message_dict
    warehouse.refresh_from_db()
    assert warehouse.manager_id == manager.pk


@pytest.mark.django_db
def test_update_warehouse_rejects_unsaved_or_inactive_warehouse(manager, warehouse):
    draft = Warehouse(name="Draft", address="Tehran Airport", manager=manager)
    with pytest.raises(ValidationError) as draft_error:
        WarehouseService.update_warehouse(draft, name="Updated")
    assert "warehouse" in draft_error.value.message_dict

    WarehouseService.deactivate_warehouse(warehouse)
    with pytest.raises(ValidationError) as inactive_error:
        WarehouseService.update_warehouse(warehouse, name="Updated")
    assert "warehouse" in inactive_error.value.message_dict

    warehouse.refresh_from_db()
    assert warehouse.name == "Central Warehouse"
    assert warehouse.is_active is False


@pytest.mark.django_db
def test_update_warehouse_allows_non_manager_updates_when_manager_is_inactive(
    manager,
    warehouse,
):
    manager.is_active = False
    manager.save(update_fields=["is_active"])

    updated = WarehouseService.update_warehouse(warehouse, name="  North Hub  ")

    assert updated.name == "North Hub"
    stored = Warehouse.objects.select_related("manager").get(pk=warehouse.pk)
    assert stored.name == "North Hub"
    assert stored.manager_id == manager.pk
    assert stored.manager.is_active is False


@pytest.mark.django_db
def test_update_warehouse_rejects_deactivation_after_instance_was_loaded(warehouse):
    Warehouse.objects.filter(pk=warehouse.pk).update(is_active=False)

    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.update_warehouse(warehouse, name="North Hub")

    assert "warehouse" in exc_info.value.message_dict
    stored = Warehouse.objects.get(pk=warehouse.pk)
    assert stored.name == "Central Warehouse"
    assert stored.is_active is False


@pytest.mark.django_db
def test_update_warehouse_preserves_unrelated_concurrent_field_changes(warehouse):
    stale_instance = Warehouse.objects.get(pk=warehouse.pk)
    Warehouse.objects.filter(pk=warehouse.pk).update(address="Updated elsewhere")

    updated = WarehouseService.update_warehouse(stale_instance, name="North Hub")

    assert updated is stale_instance
    assert updated.name == "North Hub"
    assert updated.address == "Updated elsewhere"
    stored = Warehouse.objects.get(pk=warehouse.pk)
    assert stored.name == "North Hub"
    assert stored.address == "Updated elsewhere"


@pytest.mark.django_db
def test_update_warehouse_leaves_instance_unchanged_on_save_error(
    monkeypatch,
    manager,
    warehouse,
):
    def fail_save(self, *args, **kwargs):
        raise RuntimeError("save failed")

    monkeypatch.setattr(Warehouse, "save", fail_save)

    with pytest.raises(RuntimeError, match="save failed"):
        WarehouseService.update_warehouse(warehouse, name="North Hub")

    assert warehouse.name == "Central Warehouse"
    assert warehouse.address == "Tehran Airport"
    assert warehouse.manager == manager
    stored = Warehouse.objects.get(pk=warehouse.pk)
    assert stored.name == "Central Warehouse"


@pytest.mark.django_db
def test_deactivate_warehouse_returns_current_row_and_syncs_instance(warehouse):
    Warehouse.objects.filter(pk=warehouse.pk).update(name="Renamed elsewhere")

    deactivated = WarehouseService.deactivate_warehouse(warehouse)

    assert deactivated is warehouse
    assert deactivated.name == "Renamed elsewhere"
    assert deactivated.is_active is False
    stored = Warehouse.objects.get(pk=warehouse.pk)
    assert stored.name == "Renamed elsewhere"
    assert stored.is_active is False


@pytest.mark.django_db
def test_deactivate_warehouse_soft_deletes_and_preserves_history(manager, warehouse):
    original_created_at = warehouse.created_at

    deactivated = WarehouseService.deactivate_warehouse(warehouse)
    assert deactivated.is_active is False
    assert Warehouse.objects.filter(pk=warehouse.pk).exists()

    stored = Warehouse.objects.select_related("manager").get(pk=warehouse.pk)
    assert stored.name == "Central Warehouse"
    assert stored.address == "Tehran Airport"
    assert stored.manager_id == manager.pk
    assert stored.manager == manager
    assert stored.created_at == original_created_at
    assert stored.is_active is False
    assert list(manager.managed_warehouses.all()) == [stored]

    deactivated_at = stored.updated_at
    deactivated_again = WarehouseService.deactivate_warehouse(stored)
    assert deactivated_again.is_active is False
    stored.refresh_from_db()
    assert stored.updated_at == deactivated_at


@pytest.mark.django_db
def test_deactivate_warehouse_rejects_unsaved_instance(manager):
    draft = Warehouse(name="Draft", address="Tehran Airport", manager=manager)

    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.deactivate_warehouse(draft)

    assert "warehouse" in exc_info.value.message_dict


@pytest.mark.django_db
def test_warehouse_service_locks_manager_rows(monkeypatch, manager):
    original = QuerySet.select_for_update
    calls = []

    def tracking(self, *args, **kwargs):
        assert transaction.get_connection().in_atomic_block
        calls.append(self.model)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(QuerySet, "select_for_update", tracking)
    warehouse = WarehouseService.create_warehouse("Central", "Tehran", manager)
    assert calls == [get_user_model()]

    calls.clear()
    WarehouseService.update_warehouse(warehouse, name="North", manager=manager)
    assert calls == [Warehouse, get_user_model()]


@pytest.mark.django_db
def test_integrity_errors_only_map_manager_fk_violations(monkeypatch, manager):
    def fail_manager_fk(self, *args, **kwargs):
        raise IntegrityError("manager FK missing")

    monkeypatch.setattr(Warehouse, "save", fail_manager_fk)
    with pytest.raises(ValidationError) as exc_info:
        WarehouseService.create_warehouse("Central", "Tehran", manager)
    assert "manager" in exc_info.value.message_dict

    def fail_other_integrity(self, *args, **kwargs):
        raise IntegrityError("duplicate key violates unique constraint")

    monkeypatch.setattr(Warehouse, "save", fail_other_integrity)
    with pytest.raises(IntegrityError, match="unique constraint"):
        WarehouseService.create_warehouse("Central", "Tehran", manager)


@pytest.mark.django_db
def test_get_active_warehouses_filters_inactive_and_orders_by_name(manager):
    beta = WarehouseService.create_warehouse("Beta", "Karaj", manager)
    alpha = WarehouseService.create_warehouse("Alpha", "Tehran", manager)
    gamma = WarehouseService.create_warehouse("Gamma", "Isfahan", manager)
    WarehouseService.deactivate_warehouse(alpha)

    active = WarehouseService.get_active_warehouses()
    assert list(active.values_list("pk", flat=True)) == [beta.pk, gamma.pk]
    assert Warehouse.objects.count() == 3


@pytest.mark.django_db
def test_validate_warehouse_active_guards_operations_and_assignments(manager, warehouse):
    assert validate_warehouse_active(warehouse) is warehouse

    unsaved = Warehouse(name="Draft", address="Tehran Airport", manager=manager)
    with pytest.raises(ValidationError) as unsaved_error:
        validate_warehouse_active(unsaved)
    assert "warehouse" in unsaved_error.value.message_dict

    WarehouseService.deactivate_warehouse(warehouse)
    with pytest.raises(ValidationError) as inactive_error:
        validate_warehouse_active(warehouse)
    assert "warehouse" in inactive_error.value.message_dict

    deleted = WarehouseService.create_warehouse(
        name="Deleted Warehouse",
        address="Shiraz",
        manager=manager,
    )
    Warehouse.objects.filter(pk=deleted.pk).delete()
    with pytest.raises(ValidationError) as deleted_error:
        validate_warehouse_active(deleted)
    assert "warehouse" in deleted_error.value.message_dict
