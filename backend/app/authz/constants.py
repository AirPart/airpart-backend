"""Canonical RBAC permission definitions for AirPart ERP (Release 1)."""

from enum import StrEnum


class PermissionCode(StrEnum):
    """Core domain permission codes enforced across backend and frontend."""

    # Aircraft & Helicopter Parts Management
    PARTS_READ = "parts:read"
    PARTS_CREATE = "parts:create"
    PARTS_UPDATE = "parts:update"
    PARTS_DELETE = "parts:delete"

    # Warehouse Inventory
    INVENTORY_VIEW = "inventory:view"
    INVENTORY_MANAGE = "inventory:manage"

    # Sales Operations
    SALES_MANAGE = "sales:manage"
    INVOICE_READ = "invoice:read"

    # Finance Operations
    FINANCE_APPROVE = "finance:approve"

    # Role Administration
    ROLES_ASSIGN = "roles:assign"

    # Audit Log
    AUDIT_VIEW = "audit:view"

    # Security Settings
    SECURITY_MANAGE_SETTINGS = "security:manage_settings"

    @classmethod
    def values(cls) -> list[str]:
        """Return list of all registered permission code strings for Release 1."""
        return [item.value for item in cls]