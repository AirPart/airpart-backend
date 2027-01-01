"""API views, serializers, and URL routes for inbound inventory receipts."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import path
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app.authz.permissions import require_permission
from app.inventory.api import _drf_validation_error
from app.inventory.models import (
    InboundReceipt,
    InboundReceiptItem,
    Part,
    Warehouse,
)
from app.inventory.services import InboundReceiptService


class InboundReceiptItemSerializer(serializers.ModelSerializer):
    part_name = serializers.CharField(source="part.name", read_only=True)
    part_sku = serializers.CharField(source="part.sku", read_only=True)
    line_total = serializers.DecimalField(
        max_digits=30, decimal_places=2, read_only=True
    )

    class Meta:
        model = InboundReceiptItem
        fields = (
            "id",
            "part",
            "part_name",
            "part_sku",
            "quantity",
            "unit_price",
            "line_total",
        )
        read_only_fields = fields


class InboundReceiptSerializer(serializers.ModelSerializer):
    items = InboundReceiptItemSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=30, decimal_places=2, read_only=True)

    class Meta:
        model = InboundReceipt
        fields = (
            "id",
            "supplier",
            "warehouse",
            "reference_document",
            "date",
            "status",
            "items",
            "total",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class InboundReceiptItemCreateSerializer(serializers.Serializer):
    part = serializers.PrimaryKeyRelatedField(
        queryset=Part.objects.all(),
        error_messages={
            "does_not_exist": "The selected part does not exist.",
            "incorrect_type": "Invalid part identifier.",
        },
    )
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3)
    unit_price = serializers.DecimalField(max_digits=14, decimal_places=2)

    def validate_quantity(self, value):
        if not value.is_finite():
            raise serializers.ValidationError("Quantity must be finite.")
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def validate_unit_price(self, value):
        if not value.is_finite():
            raise serializers.ValidationError("Unit price must be finite.")
        if value < 0:
            raise serializers.ValidationError("Unit price must be zero or greater.")
        return value


class InboundReceiptCreateSerializer(serializers.Serializer):
    supplier = serializers.CharField(max_length=255)
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        error_messages={"does_not_exist": "The selected warehouse does not exist."},
    )
    reference_document = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    date = serializers.DateField(required=False)
    items = InboundReceiptItemCreateSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("At least one item is required.")
        return value


class InboundReceiptListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("inventory:view")
    def get(self, request):
        receipts = InboundReceiptService.get_inbound_receipts()
        return Response(InboundReceiptSerializer(receipts, many=True).data)

    @require_permission("inventory:manage")
    def post(self, request):
        serializer = InboundReceiptCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        items = [
            {
                "part": item["part"],
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
            }
            for item in data["items"]
        ]
        try:
            receipt = InboundReceiptService.create_inbound_receipt(
                supplier=data["supplier"],
                warehouse=data["warehouse"],
                items=items,
                reference_document=data.get("reference_document", ""),
                date=data.get("date"),
            )
        except DjangoValidationError as exc:
            raise _drf_validation_error(exc) from exc
        return Response(
            InboundReceiptSerializer(receipt).data,
            status=status.HTTP_201_CREATED,
        )


urlpatterns = [
    path(
        "inbound-receipts/",
        InboundReceiptListCreateView.as_view(),
        name="inbound-receipt-list",
    ),
]
