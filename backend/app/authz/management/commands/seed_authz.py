from app.authz.models import Permission, Role, RolePermission, UserRole
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.db import transaction

User = get_user_model()


class Command(BaseCommand):
    """Seed initial roles, permissions, matrix mappings, and user roles."""

    help = "Seeds initial roles and permissions for AirPart ERP authz module."

    ROLES_DATA = {
        "SUPER_ADMIN": "System-wide super administrator with full access.",
        "SALES": "Sales department staff responsible for orders and invoices.",
        "WAREHOUSE": "Warehouse staff managing aviation parts, stock, and hangar inventory.",
        "FINANCE": "Financial department staff for approving invoices and fiscal ops.",
    }

    PERMISSIONS_DATA = [
        # Dashboard & Navigation Permissions
        {
            "code": "inventory:view",
            "name": "View Inventory Dashboard",
            "description": "Can access parts dashboard.",
        },
        {
            "code": "inventory:manage",
            "name": "Manage Inventory",
            "description": "Can create/edit parts and stocks.",
        },
        {
            "code": "invoice:read",
            "name": "View Invoices",
            "description": "Can view invoices.",
        },
        {
            "code": "sales:manage",
            "name": "Manage Sales",
            "description": "Can create and manage customer invoices.",
        },
        {
            "code": "finance:approve",
            "name": "Approve Invoices",
            "description": "Can approve financial invoices.",
        },
        {
            "code": "roles:assign",
            "name": "Assign Roles",
            "description": "Can assign roles to users.",
        },
        {
            "code": "audit:view",
            "name": "View Authentication Audit Log",
            "description": "Can view authentication audit log records.",
        },
        {
            "code": "security:manage_settings",
            "name": "Manage Security Settings",
            "description": "Can access security settings and change password controls.",
        },
        # Granular Parts CRUD Permissions
        {
            "code": "parts:create",
            "name": "Create Aircraft Part",
            "description": "Can add new parts to inventory.",
        },
        {
            "code": "parts:read",
            "name": "View Aircraft Part",
            "description": "Can view parts inventory details.",
        },
        {
            "code": "parts:update",
            "name": "Update Aircraft Part",
            "description": "Can modify aviation part details.",
        },
        {
            "code": "parts:delete",
            "name": "Delete Aircraft Part",
            "description": "Can remove parts from system.",
        },
    ]

    # Role to Permission Codes Mapping
    ROLE_PERMISSIONS_MAPPING = {
        "SUPER_ADMIN": [
            "inventory:view",
            "inventory:manage",
            "invoice:read",
            "sales:manage",
            "finance:approve",
            "roles:assign",
            "audit:view",
            "security:manage_settings",
            "parts:create",
            "parts:read",
            "parts:update",
            "parts:delete",
        ],
        "WAREHOUSE": [
            "inventory:view",
            "inventory:manage",
            "parts:create",
            "parts:read",
            "parts:update",
        ],
        "SALES": [
            "invoice:read",
            "inventory:view",
            "sales:manage",
            "parts:read",
        ],
        "FINANCE": [
            "finance:approve",
            "parts:read",
        ],
    }

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Starting Authz seeding process..."))

        with transaction.atomic():
            roles = self._seed_roles()
            permissions = self._seed_permissions()
            self._link_role_permissions(roles, permissions)
            self._link_existing_users(roles)

        # Clear authorization cache to ensure immediate effect
        cache.clear()
        self.stdout.write(
            self.style.SUCCESS(
                "Authz seeding completed successfully and cache cleared!"
            )
        )

    def _seed_roles(self) -> dict[str, Role]:
        roles = {}
        for name, description in self.ROLES_DATA.items():
            role, created = Role.objects.get_or_create(
                name=name,
                defaults={"description": description},
            )
            roles[name] = role
            status = "Created" if created else "Found"
            self.stdout.write(f"[{status}] Role: {role.name}")
        return roles

    def _seed_permissions(self) -> dict[str, Permission]:
        permissions = {}
        for p_data in self.PERMISSIONS_DATA:
            perm, created = Permission.objects.get_or_create(
                code=p_data["code"],
                defaults={"name": p_data["name"], "description": p_data["description"]},
            )
            permissions[perm.code] = perm
            status = "Created" if created else "Found"
            self.stdout.write(f"[{status}] Permission: {perm.code}")
        return permissions

    def _link_role_permissions(
        self, roles: dict[str, Role], permissions: dict[str, Permission]
    ):
        for role_name, perm_codes in self.ROLE_PERMISSIONS_MAPPING.items():
            role = roles.get(role_name)
            if not role:
                continue
            for code in perm_codes:
                perm = permissions.get(code)
                if not perm:
                    continue
                _, created = RolePermission.objects.get_or_create(
                    role=role, permission=perm
                )
                if created:
                    self.stdout.write(f"Linked [{role.name}] -> [{perm.code}]")

    def _link_existing_users(self, roles: dict[str, Role]):
        """Map active users in DB to roles based on role field, username, or superuser status."""
        for user in User.objects.filter(is_active=True):
            assigned_role = None
            raw_role = (getattr(user, "role", "") or "").upper()
            username = user.username.lower()

            if getattr(user, "is_superuser", False) or "admin" in username:
                assigned_role = roles.get("SUPER_ADMIN")
            elif (
                raw_role == "SALES"
                or "sales" in username
                or username in ["alice", "bob"]
            ):
                assigned_role = roles.get("SALES")
            elif (
                raw_role in ["WAREHOUSE", "INVENTORY"]
                or "warehouse" in username
                or "jaffar" in username
            ):
                assigned_role = roles.get("WAREHOUSE")
            elif raw_role == "FINANCE" or "finance" in username or username == "carol":
                assigned_role = roles.get("FINANCE")

            if assigned_role:
                _, created = UserRole.objects.get_or_create(
                    user=user, role=assigned_role
                )
                if created:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"Assigned User '{user.username}' to Role '{assigned_role.name}'"
                        )
                    )
