import { useCallback } from "react";
import { useAuth } from "./AuthContext";
import type { PermissionCode, UserDto } from "@airpart/api-types";

// Type guard to ensure user object is valid for permission checks
function isValidUserForPermissions(user: any): user is UserDto {
  return user && (user.is_superuser || Array.isArray(user.permissions));
}

export function usePermission() {
  const { user } = useAuth();

  const hasPermission = useCallback(
    (permissionCode: PermissionCode): boolean => {
      if (!isValidUserForPermissions(user)) {
        return false;
      }
      if (user.is_superuser) {
        return true;
      }
      return user.permissions.includes(permissionCode);
    },
    [user], // Re-run if user object changes
  );

  const hasAnyPermission = useCallback(
    (permissionCodes: PermissionCode[]): boolean => {
      if (!isValidUserForPermissions(user)) {
        return false;
      }
      if (user.is_superuser) {
        return true;
      }
      return permissionCodes.some((code) => user.permissions.includes(code));
    },
    [user], // Re-run if user object changes
  );

  return {
    hasPermission,
    hasAnyPermission,
  };
}