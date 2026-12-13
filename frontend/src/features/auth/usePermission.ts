import { useCallback } from "react";
import { useAuth } from "./AuthContext";
import type { UserDto } from "@airpart/api-types";

// Type guard to ensure user object is valid for permission checks
function isValidUserForPermissions(user: any): user is UserDto {
  return user && Array.isArray(user.permissions);
}

export function usePermission() {
  const { user } = useAuth();

  const hasPermission = useCallback(
    (permissionCode: string): boolean => {
      if (!isValidUserForPermissions(user)) {
        return false;
      }
      return user.permissions.includes(permissionCode);
    },
    [user], // Re-run if user object changes
  );

  const hasAnyPermission = useCallback(
    (permissionCodes: string[]): boolean => {
      if (!isValidUserForPermissions(user)) {
        return false;
      }
      return permissionCodes.some((code) => user.permissions.includes(code));
    },
    [user], // Re-run if user object changes
  );

  // Optional: Add hasAllPermissions if needed for specific scenarios
  // const hasAllPermissions = useCallback(
  //   (permissionCodes: string[]): boolean => {
  //     if (!isValidUserForPermissions(user)) {
  //       return false;
  //     }
  //     return permissionCodes.every((code) => user.permissions.includes(code));
  //   },
  //   [user],
  // );

  return {
    hasPermission,
    hasAnyPermission,
    // hasAllPermissions, // Uncomment if you add this method
  };
}