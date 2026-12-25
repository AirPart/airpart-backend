import pytest
from django.core.exceptions import ValidationError

from app.inventory.models import ProductCategory
from app.inventory.services import CategoryHierarchyService
from app.inventory.services.category_hierarchy import (
    validate_parent_assignment,
    validate_sibling_name,
    would_create_parent_cycle,
)


@pytest.fixture
def hierarchy(db):
    root = CategoryHierarchyService.create_category(name="Avionics")
    child = CategoryHierarchyService.create_category(name="Radios", parent=root)
    grandchild = CategoryHierarchyService.create_category(name="VHF", parent=child)
    return root, child, grandchild


@pytest.mark.django_db
def test_create_category_supports_multilevel_hierarchy_and_optional_parent():
    root = CategoryHierarchyService.create_category(name="  Avionics  ")
    child = CategoryHierarchyService.create_category(name="Radios", parent=root)
    grandchild = CategoryHierarchyService.create_category(name="VHF", parent=child)

    assert root.name == "Avionics"
    assert root.parent is None
    assert child.parent == root
    assert grandchild.parent == child
    assert child in root.children.all()
    assert grandchild in child.children.all()
    assert [node.is_active for node in (root, child, grandchild)] == [True, True, True]
    assert all(node.created_at is not None for node in (root, child, grandchild))


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["", "   ", "x" * 256])
def test_create_category_rejects_invalid_names(name):
    with pytest.raises(ValidationError) as exc_info:
        CategoryHierarchyService.create_category(name=name)

    assert "name" in exc_info.value.message_dict


@pytest.mark.django_db
def test_create_category_rejects_unsaved_parent():
    draft = ProductCategory(name="Draft")

    with pytest.raises(ValidationError) as exc_info:
        CategoryHierarchyService.create_category(name="Child", parent=draft)

    assert "parent" in exc_info.value.message_dict


@pytest.mark.django_db
def test_update_category_renames_and_preserves_parent(hierarchy):
    root, child, _ = hierarchy

    updated = CategoryHierarchyService.update_category(child, name="  Communications  ")

    assert updated.pk == child.pk
    updated.refresh_from_db()
    assert updated.name == "Communications"
    assert updated.parent == root
    assert updated.is_active is True


@pytest.mark.django_db
def test_reparent_category_moves_subtree_and_preserves_descendants(hierarchy):
    root, child, grandchild = hierarchy
    mechanical = CategoryHierarchyService.create_category(name="Mechanical")

    moved = CategoryHierarchyService.reparent_category(child, mechanical)

    assert moved.parent == mechanical
    child.refresh_from_db()
    grandchild.refresh_from_db()
    assert child.parent == mechanical
    assert grandchild.parent == child
    assert grandchild in child.children.all()
    assert child not in root.children.all()

    moved_to_root = CategoryHierarchyService.reparent_category(child, None)

    child.refresh_from_db()
    grandchild.refresh_from_db()
    assert moved_to_root.parent is None
    assert child.parent is None
    assert grandchild.parent == child


@pytest.mark.django_db
def test_reparent_rejects_self_parent(hierarchy):
    root, _, _ = hierarchy

    with pytest.raises(ValidationError) as exc_info:
        CategoryHierarchyService.reparent_category(root, root)

    assert "parent" in exc_info.value.message_dict
    root.refresh_from_db()
    assert root.parent is None


@pytest.mark.django_db
def test_reparent_rejects_descendant_cycle_without_changing_category(hierarchy):
    root, child, grandchild = hierarchy

    for invalid_parent in (child, grandchild):
        with pytest.raises(ValidationError) as exc_info:
            CategoryHierarchyService.reparent_category(root, invalid_parent)

        assert "parent" in exc_info.value.message_dict
        root.refresh_from_db()
        assert root.parent is None


@pytest.mark.django_db
def test_duplicate_root_and_sibling_names_are_rejected():
    root = CategoryHierarchyService.create_category(name="Avionics")
    radios = CategoryHierarchyService.create_category(name="Radios", parent=root)
    gps = CategoryHierarchyService.create_category(name="GPS", parent=root)
    mechanical = CategoryHierarchyService.create_category(name="Mechanical")
    mechanical_radios = CategoryHierarchyService.create_category(
        name="Radios",
        parent=mechanical,
    )

    with pytest.raises(ValidationError) as root_error:
        CategoryHierarchyService.create_category(name="Avionics")
    assert "name" in root_error.value.message_dict

    with pytest.raises(ValidationError) as child_error:
        CategoryHierarchyService.create_category(name="Radios", parent=root)
    assert "name" in child_error.value.message_dict

    with pytest.raises(ValidationError):
        CategoryHierarchyService.update_category(gps, name="Radios")
    gps.refresh_from_db()
    assert gps.name == "GPS"

    with pytest.raises(ValidationError):
        CategoryHierarchyService.reparent_category(mechanical_radios, root)
    mechanical_radios.refresh_from_db()
    assert mechanical_radios.parent == mechanical
    assert radios.name == "Radios"


@pytest.mark.django_db
def test_sibling_validation_helper_allows_same_name_under_different_parents():
    root_a = CategoryHierarchyService.create_category(name="Avionics")
    root_b = CategoryHierarchyService.create_category(name="Mechanical")
    child_a = CategoryHierarchyService.create_category(name="Other", parent=root_a)
    child_b = CategoryHierarchyService.create_category(name="Other", parent=root_b)

    validate_sibling_name("Other", root_a, exclude_pk=child_a.pk)
    validate_sibling_name("Other", root_b, exclude_pk=child_b.pk)

    with pytest.raises(ValidationError):
        validate_sibling_name("Other", root_a)

    assert child_a.name == child_b.name == "Other"


@pytest.mark.django_db
def test_cycle_helper_detects_descendant_and_allows_unrelated_branch(hierarchy):
    root, _, grandchild = hierarchy
    unrelated = CategoryHierarchyService.create_category(name="Mechanical")

    assert would_create_parent_cycle(root, grandchild) is True
    assert would_create_parent_cycle(root, root) is True
    assert would_create_parent_cycle(root, unrelated) is False

    with pytest.raises(ValidationError):
        validate_parent_assignment(root, grandchild)


@pytest.mark.django_db
def test_deactivate_preserves_node_and_subtree_and_filters_active_selectors(hierarchy):
    root, child, grandchild = hierarchy

    deactivated = CategoryHierarchyService.deactivate_category(child)
    deactivated_again = CategoryHierarchyService.deactivate_category(child)

    assert deactivated.is_active is False
    assert deactivated_again.is_active is False
    child.refresh_from_db()
    grandchild.refresh_from_db()
    assert child.is_active is False
    assert child.parent == root
    assert grandchild.is_active is True
    assert grandchild.parent == child
    assert ProductCategory.objects.count() == 3

    active_categories = CategoryHierarchyService.get_active_categories()
    assert set(active_categories.values_list("pk", flat=True)) == {
        root.pk,
        grandchild.pk,
    }
    assert list(active_categories.values_list("name", flat=True)) == ["Avionics", "VHF"]


@pytest.mark.django_db
def test_deactivating_parent_preserves_active_child_row_and_relation(hierarchy):
    root, child, grandchild = hierarchy

    CategoryHierarchyService.deactivate_category(root)

    root.refresh_from_db()
    child.refresh_from_db()
    grandchild.refresh_from_db()
    assert root.is_active is False
    assert child.is_active is True
    assert grandchild.is_active is True
    assert child.parent == root
    assert grandchild.parent == child
    assert ProductCategory.objects.filter(pk=root.pk).exists()
    assert ProductCategory.objects.filter(pk=child.pk).exists()
    assert ProductCategory.objects.filter(pk=grandchild.pk).exists()


@pytest.mark.django_db
def test_update_category_restores_instance_on_validation_error(hierarchy):
    _, child, _ = hierarchy
    original_parent = child.parent

    with pytest.raises(ValidationError):
        CategoryHierarchyService.update_category(
            child,
            name="",
            parent=original_parent,
        )

    assert child.name == "Radios"
    assert child.parent == original_parent
    child.refresh_from_db()
    assert child.name == "Radios"
    assert child.parent == original_parent
