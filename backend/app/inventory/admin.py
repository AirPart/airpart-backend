from django.contrib import admin

from .models import ProductCategory, Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("name", "manager", "is_active", "created_at", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("name", "address", "manager__username")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "is_active", "created_at", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
