from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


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
