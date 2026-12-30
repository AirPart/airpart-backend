"""API views, serializers, and URL routes for product categories."""

from collections import defaultdict

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from django.urls import path
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app.authz.permissions import require_permission
from app.inventory.api import _drf_validation_error, _parse_active_only
from app.inventory.models import ProductCategory
from app.inventory.services import CategoryHierarchyService


class CategoryTreeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    parent = serializers.PrimaryKeyRelatedField(read_only=True)
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    children = serializers.SerializerMethodField()

    def get_children(self, obj):
        children = getattr(obj, "_tree_children", [])
        return CategoryTreeSerializer(children, many=True).data


class CategoryCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    parent = serializers.PrimaryKeyRelatedField(
        queryset=ProductCategory.objects.all(),
        required=False,
        allow_null=True,
    )


class CategoryUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    parent = serializers.PrimaryKeyRelatedField(
        queryset=ProductCategory.objects.all(),
        required=False,
        allow_null=True,
    )


def _get_category(pk: int) -> ProductCategory:
    try:
        return ProductCategory.objects.get(pk=pk)
    except ProductCategory.DoesNotExist as exc:
        raise Http404 from exc


def _children_by_parent() -> dict[int | None, list[ProductCategory]]:
    grouped = defaultdict(list)
    for category in ProductCategory.objects.all():
        grouped[category.parent_id].append(category)
    return grouped


def _attach_children(
    category: ProductCategory,
    grouped: dict[int | None, list[ProductCategory]],
    *,
    active_only: bool = False,
) -> ProductCategory:
    children = grouped.get(category.pk, [])
    if active_only:
        children = [child for child in children if child.is_active]
    category._tree_children = sorted(children, key=lambda item: (item.name, item.pk))
    for child in category._tree_children:
        _attach_children(child, grouped, active_only=active_only)
    return category


def _tree(active_only: bool = False) -> list[ProductCategory]:
    grouped = _children_by_parent()
    roots = grouped.get(None, [])
    if active_only:
        roots = [root for root in roots if root.is_active]
    roots = sorted(roots, key=lambda item: (item.name, item.pk))
    return [
        _attach_children(root, grouped, active_only=active_only)
        for root in roots
    ]


def _serialize_node(category: ProductCategory) -> dict:
    return CategoryTreeSerializer(
        _attach_children(category, _children_by_parent())
    ).data


class CategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:view")
    def get(self, request):
        active_only = _parse_active_only(request)
        return Response(CategoryTreeSerializer(_tree(active_only), many=True).data)

    @require_permission("inventory:manage")
    def post(self, request):
        serializer = CategoryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            category = CategoryHierarchyService.create_category(
                name=data["name"],
                parent=data.get("parent"),
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(_serialize_node(category), status=status.HTTP_201_CREATED)


class CategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:view")
    def get(self, request, pk: int):
        return Response(_serialize_node(_get_category(pk)))

    @require_permission("inventory:manage")
    def put(self, request, pk: int):
        return self._update(request, pk, partial=False)

    @require_permission("inventory:manage")
    def patch(self, request, pk: int):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk: int, *, partial: bool):
        category = _get_category(pk)
        if not partial and "name" not in request.data:
            raise DRFValidationError({"name": ["This field is required."]})

        serializer = CategoryUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            CategoryHierarchyService.update_category(
                category,
                **serializer.validated_data,
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(_serialize_node(category))


class CategoryDeactivateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:manage")
    def post(self, request, pk: int):
        category = _get_category(pk)
        try:
            CategoryHierarchyService.deactivate_category(category)
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(_serialize_node(category))


urlpatterns = [
    path("categories/", CategoryListCreateView.as_view(), name="category-list"),
    path(
        "categories/<int:pk>/",
        CategoryDetailView.as_view(),
        name="category-detail",
    ),
    path(
        "categories/<int:pk>/deactivate/",
        CategoryDeactivateView.as_view(),
        name="category-deactivate",
    ),
]
