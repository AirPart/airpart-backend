"""API views, serializers, and URL routes for inbound inventory receipts."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import path
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app.authz.permissions import require_permission
from app.inventory.api import _drf_validation_error
from app.inventory.models import InboundReceipt, Warehouse
from app.inventory.services import InboundReceiptService


class InboundReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = InboundReceipt
        fields = (
            "id", "supplier", "warehouse", "reference_document",
            "date", "status", "created_at", "updated_at",
        )
        read_only_fields = fields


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
        try:
            receipt = InboundReceiptService.create_inbound_receipt(
                supplier=data["supplier"],
                warehouse=data["warehouse"],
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
