from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

_CENT = Decimal("0.01")


class UnitOfMeasure(models.TextChoices):
    """Supported primary units of measure for inventory parts."""

    PIECES = "pcs", "Pieces"
    KILOGRAMS = "kg", "Kilograms"
    METERS = "meters", "Meters"


class Warehouse(models.Model):
    """Physical location that stores inventory items."""

    name = models.CharField(max_length=255)
    address = models.TextField()
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="managed_warehouses",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "id")
        indexes = [
            models.Index(fields=["is_active", "name"], name="wh_active_name_idx"),
        ]
        verbose_name = "warehouse"
        verbose_name_plural = "warehouses"

    def __str__(self) -> str:
        return self.name


class ProductCategory(models.Model):
    """Hierarchical product classification used by inventory items."""

    name = models.CharField(max_length=255)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "id")
        constraints = [
            models.UniqueConstraint(
                fields=["parent", "name"],
                condition=models.Q(parent__isnull=False),
                name="uniq_category_parent_name",
            ),
            models.UniqueConstraint(
                fields=["name"],
                condition=models.Q(parent__isnull=True),
                name="uniq_category_root_name",
            ),
            models.CheckConstraint(
                condition=~models.Q(parent=models.F("id")),
                name="category_parent_not_self",
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "name"], name="cat_active_name_idx"),
            models.Index(
                fields=["parent", "is_active"], name="cat_parent_active_idx"
            ),
        ]
        verbose_name = "product category"
        verbose_name_plural = "product categories"

    def clean(self) -> None:
        super().clean()
        if self.parent_id is None:
            return

        if self.pk and self.parent_id == self.pk:
            raise ValidationError(
                {"parent": "A category cannot be its own parent."}
            )

        parent = (
            type(self).objects.filter(pk=self.parent_id)
            .only("pk", "parent_id")
            .first()
        )
        if parent is None:
            raise ValidationError(
                {"parent": "The selected parent category does not exist."}
            )

        seen: set[int] = set()
        while parent is not None:
            if self.pk and parent.pk == self.pk:
                raise ValidationError(
                    {"parent": "A category cannot be moved under its descendant."}
                )
            if parent.pk in seen:
                break
            seen.add(parent.pk)
            parent_id = parent.parent_id
            if parent_id is None:
                break
            parent = (
                type(self).objects.filter(pk=parent_id)
                .only("pk", "parent_id")
                .first()
            )

    def __str__(self) -> str:
        return self.name


class Part(models.Model):
    """Item master record identified by unique SKU and barcode."""

    name = models.CharField(max_length=255)
    category = models.ForeignKey(
        ProductCategory,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="parts",
    )
    sku = models.CharField(max_length=64, unique=True)
    barcode = models.CharField(max_length=64, unique=True)
    primary_uom = models.CharField(
        max_length=16,
        choices=UnitOfMeasure.choices,
        default=UnitOfMeasure.PIECES,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name", "id")
        constraints = [
            models.UniqueConstraint(
                Lower("sku"),
                name="uniq_part_sku_ci",
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "name"], name="part_active_name_idx"),
        ]
        verbose_name = "part"
        verbose_name_plural = "parts"

    def __str__(self) -> str:
        return self.name


class InboundReceipt(models.Model):
    """Header for goods received into a destination warehouse."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        FINALIZED = "finalized", "Finalized"

    supplier = models.CharField(max_length=255)
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="inbound_receipts",
    )
    reference_document = models.CharField(max_length=255, blank=True, default="")
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-date", "-id")
        indexes = [
            models.Index(fields=["status", "date"], name="rec_status_date_idx"),
            models.Index(fields=["warehouse", "status"], name="rec_wh_status_idx"),
        ]
        verbose_name = "inbound receipt"
        verbose_name_plural = "inbound receipts"

    @property
    def total(self) -> Decimal:
        values = [item.line_total for item in self.items.all()]
        return sum(values, Decimal("0.00")).quantize(_CENT, rounding=ROUND_HALF_UP)

    def __str__(self) -> str:
        reference = self.reference_document or self.supplier
        return f"{reference} ({self.date})"


class InboundReceiptItem(models.Model):
    """Line item stored on an inbound receipt."""

    inbound_receipt = models.ForeignKey(
        InboundReceipt,
        on_delete=models.CASCADE,
        related_name="items",
    )
    part = models.ForeignKey(
        Part,
        on_delete=models.PROTECT,
        related_name="inbound_receipt_items",
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        ordering = ("id",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="rec_item_qty_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="rec_item_price_nonnegative",
            ),
        ]
        verbose_name = "inbound receipt item"
        verbose_name_plural = "inbound receipt items"

    @property
    def line_total(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(
            _CENT,
            rounding=ROUND_HALF_UP,
        )

    def __str__(self) -> str:
        return f"{self.part_id} x {self.quantity}"
