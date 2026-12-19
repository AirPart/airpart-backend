"""Service for regenerating Casbin policy from database sources."""

import logging
import tempfile
from pathlib import Path
from typing import List

from app.authz.enforcer import get_enforcer
from app.authz.models import RolePermission, UserRole
from django.conf import settings

logger = logging.getLogger(__name__)


class PolicySyncService:
    """Regenerate Casbin policy.csv from UserRole and RolePermission database tables."""

    # Guard flag to prevent signal recursion
    _regenerating = False

    @classmethod
    def regenerate_policy(cls) -> dict:
        """
        Regenerate policy.csv from database and reload Casbin enforcer.

        Builds policy lines from:
        - RolePermission: p lines (role, domain, object, action)
        - UserRole: g lines (user, role, domain)

        Returns:
            dict: Metadata including line counts and status
        """
        if cls._regenerating:
            logger.debug(
                "Policy regeneration already in progress; skipping recursive call"
            )
            return {"status": "skipped", "reason": "recursive_call"}

        cls._regenerating = True
        try:
            policy_lines = cls._build_policy_lines()
            cls._write_policy_file(policy_lines)
            cls._reload_enforcer()
            logger.info(
                f"Policy regenerated successfully. "
                f"p_lines={policy_lines['p_count']}, g_lines={policy_lines['g_count']}"
            )
            return {
                "status": "success",
                "p_count": policy_lines["p_count"],
                "g_count": policy_lines["g_count"],
            }
        except Exception as e:
            logger.error(f"Failed to regenerate policy: {e}", exc_info=True)
            return {"status": "error", "detail": str(e)}
        finally:
            cls._regenerating = False

    @staticmethod
    def _build_policy_lines() -> dict:
        """
        Build policy lines from database.

        Returns:
            dict: Contains 'p_lines', 'g_lines', 'p_count', 'g_count'
        """
        p_lines = []
        g_lines = []

        # Build p lines from RolePermission (role permissions)
        role_perms = RolePermission.objects.select_related("role", "permission").filter(
            deleted_at__isnull=True, role__deleted_at__isnull=True
        )

        for rp in role_perms:
            role_name = rp.role.name
            # Split permission code (e.g., "inventory:view" -> "inventory", "view")
            code_parts = rp.permission.code.split(":", 1)
            if len(code_parts) == 2:
                obj, act = code_parts
                # Format: p, subject (role), domain, object, action
                p_line = f"p, {role_name}, *, {obj}, {act}"
                p_lines.append(p_line)

        # Build g lines from UserRole (group/role assignments)
        user_roles = UserRole.objects.select_related("user", "role").filter(
            deleted_at__isnull=True,
            user__is_active=True,
            role__deleted_at__isnull=True,
        )

        for ur in user_roles:
            username = ur.user.username
            role_name = ur.role.name
            domain = ur.user.domain
            # Format: g, user, role, domain
            g_line = f"g, {username}, {role_name}, {domain}"
            g_lines.append(g_line)

        return {
            "p_lines": p_lines,
            "g_lines": g_lines,
            "p_count": len(p_lines),
            "g_count": len(g_lines),
        }

    @staticmethod
    def _write_policy_file(policy_data: dict) -> None:
        """
        Atomically write policy lines to policy.csv.

        Uses temp file + rename to prevent corruption on write failure.

        Args:
            policy_data: dict with 'p_lines' and 'g_lines'
        """
        policy_path = Path(settings.CASBIN_POLICY_PATH)

        # Ensure parent directory exists
        policy_path.parent.mkdir(parents=True, exist_ok=True)

        all_lines = policy_data["p_lines"] + policy_data["g_lines"]

        # Write to temp file in same directory for atomic rename
        with tempfile.NamedTemporaryFile(
            mode="w", dir=policy_path.parent, delete=False, suffix=".tmp"
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            for line in all_lines:
                tmp_file.write(f"{line}\n")

        # Atomically replace old policy file
        try:
            tmp_path.replace(policy_path)
            logger.debug(f"Policy file written: {policy_path}")
        except OSError as e:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError(f"Failed to write policy file: {e}") from e

    @staticmethod
    def _reload_enforcer() -> None:
        """
        Reload Casbin enforcer to pick up new policy.

        Clears the enforcer cache and reloads from disk.
        """
        try:
            # Clear the enforcer cache
            get_enforcer.cache_clear()
            # Re-instantiate enforcer (will load new policy from disk)
            enforcer = get_enforcer()
            logger.debug(
                f"Enforcer reloaded. Policy rules: {len(enforcer.get_policy())}"
            )
        except Exception as e:
            logger.error(f"Failed to reload enforcer: {e}", exc_info=True)
            raise RuntimeError(f"Enforcer reload failed: {e}") from e
