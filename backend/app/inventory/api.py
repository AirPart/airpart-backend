"""Inventory API views, serializers, and URL routes."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from django.urls import path
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app.authz.permissions import require_permission
from app.inventory.models import Part, ProductCategory, UnitOfMeasure, Warehouse
from app.inventory.services import PartService, WarehouseService

User = get_user_model()


def _drf_validation_error(exc: DjangoValidationError) -> DRFValidationError:
    message_dict = getattr(exc, "message_dict", None)
    if message_dict is None:
        return DRFValidationError({"detail": [str(message) for message in exc.messages]})
    detail = {}
    for field, messages in message_dict.items():
        if not isinstance(messages, list):
            messages = [messages]
        detail[field] = [str(message) for message in messages]
    return DRFValidationError(detail)


class UnitOfMeasureListSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


class PartSerializer(serializers.ModelSerializer):
    primary_uom_display = serializers.CharField(
        source="get_primary_uom_display",
        read_only=True,
    )
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = Part
        fields = (
            "id",
            "name",
            "sku",
            "barcode",
            "primary_uom",
            "primary_uom_display",
            "category",
            "category_name",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "is_active", "created_at", "updated_at")

    def get_category_name(self, obj: Part) -> str | None:
        return obj.category.name if obj.category is not None else None


class PartCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    sku = serializers.CharField(max_length=64)
    barcode = serializers.CharField(max_length=64)
    primary_uom = serializers.ChoiceField(
        choices=UnitOfMeasure.choices,
        required=False,
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=ProductCategory.objects.all(),
        required=False,
        allow_null=True,
        error_messages={"does_not_exist": "The selected category does not exist."},
    )


class PartUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    sku = serializers.CharField(max_length=64, required=False)
    barcode = serializers.CharField(max_length=64, required=False)
    primary_uom = serializers.ChoiceField(
        choices=UnitOfMeasure.choices,
        required=False,
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=ProductCategory.objects.all(),
        required=False,
        allow_null=True,
        error_messages={"does_not_exist": "The selected category does not exist."},
    )


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = (
            "id",
            "name",
            "address",
            "manager",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "is_active", "created_at", "updated_at")


class WarehouseCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    address = serializers.CharField()
    manager = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())


class WarehouseUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    address = serializers.CharField(required=False)
    manager = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
    )


def _parse_active_only(request) -> bool:
    raw_value = request.query_params.get("active_only")
    if raw_value is None:
        return False
    normalized = raw_value.strip().lower()
    if normalized in {"1", "true", "yes"}:
        return True
    if normalized in {"0", "false", "no"}:
        return False
    raise DRFValidationError({"active_only": ["Use true or false."]})


class UnitOfMeasureListView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("parts:read")
    def get(self, request):
        choices = [
            {"value": value, "label": label}
            for value, label in UnitOfMeasure.choices
        ]
        return Response(UnitOfMeasureListSerializer(choices, many=True).data)


class PartListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("parts:read")
    def get(self, request):
        active_only = _parse_active_only(request)
        parts = PartService.get_parts(active_only=active_only)
        return Response(PartSerializer(parts, many=True).data)

    @require_permission("parts:create")
    def post(self, request):
        serializer = PartCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            part = PartService.create_part(
                name=data["name"],
                sku=data["sku"],
                barcode=data["barcode"],
                primary_uom=data.get("primary_uom", UnitOfMeasure.PIECES),
                category=data.get("category"),
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(PartSerializer(part).data, status=status.HTTP_201_CREATED)


class PartDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk: int) -> Part:
        try:
            return Part.objects.select_related("category").get(pk=pk)
        except Part.DoesNotExist as exc:
            raise Http404 from exc

    @require_permission("parts:read")
    def get(self, request, pk: int):
        return Response(PartSerializer(self.get_object(pk)).data)

    @require_permission("parts:update")
    def put(self, request, pk: int):
        return self._update(request, pk, partial=False)

    @require_permission("parts:update")
    def patch(self, request, pk: int):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk: int, *, partial: bool):
        part = self.get_object(pk)
        if not partial:
            required_fields = ("name", "sku", "barcode", "primary_uom")
            missing = [field for field in required_fields if field not in request.data]
            if missing:
                raise DRFValidationError(
                    {
                        field: ["This field is required."]
                        for field in missing
                    }
                )

        serializer = PartUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            PartService.update_part(part, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(PartSerializer(part).data)


def _get_warehouse(pk: int) -> Warehouse:
    try:
        return Warehouse.objects.get(pk=pk)
    except Warehouse.DoesNotExist as exc:
        raise Http404 from exc


class WarehouseListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:view")
    def get(self, request):
        active_only = _parse_active_only(request)
        warehouses = (
            WarehouseService.get_active_warehouses()
            if active_only
            else Warehouse.objects.all()
        )
        return Response(WarehouseSerializer(warehouses, many=True).data)

    @require_permission("inventory:manage")
    def post(self, request):
        serializer = WarehouseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            warehouse = WarehouseService.create_warehouse(
                name=data["name"],
                address=data["address"],
                manager=data["manager"],
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(
            WarehouseSerializer(warehouse).data,
            status=status.HTTP_201_CREATED,
        )


class WarehouseDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:view")
    def get(self, request, pk: int):
        return Response(WarehouseSerializer(_get_warehouse(pk)).data)

    @require_permission("inventory:manage")
    def put(self, request, pk: int):
        return self._update(request, pk, partial=False)

    @require_permission("inventory:manage")
    def patch(self, request, pk: int):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk: int, *, partial: bool):
        warehouse = _get_warehouse(pk)
        if not partial:
            required_fields = ("name", "address", "manager")
            missing = [
                field for field in required_fields if field not in request.data
            ]
            if missing:
                raise DRFValidationError(
                    {field: ["This field is required."] for field in missing}
                )

        serializer = WarehouseUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            WarehouseService.update_warehouse(
                warehouse,
                **serializer.validated_data,
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(WarehouseSerializer(warehouse).data)


class WarehouseDeactivateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:manage")
    def post(self, request, pk: int):
        warehouse = _get_warehouse(pk)
        try:
            WarehouseService.deactivate_warehouse(warehouse)
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(WarehouseSerializer(warehouse).data)


urlpatterns = [
    path("parts/", PartListCreateView.as_view(), name="part-list"),
    path(
        "parts/unit-of-measures/",
        UnitOfMeasureListView.as_view(),
        name="part-unit-of-measures",
    ),
    path("parts/<int:pk>/", PartDetailView.as_view(), name="part-detail"),
    path("warehouses/", WarehouseListCreateView.as_view(), name="warehouse-list"),
    path(
        "warehouses/<int:pk>/",
        WarehouseDetailView.as_view(),
        name="warehouse-detail",
    ),
    path(
        "warehouses/<int:pk>/deactivate/",
        WarehouseDeactivateView.as_view(),
        name="warehouse-deactivate",
    ),
]
