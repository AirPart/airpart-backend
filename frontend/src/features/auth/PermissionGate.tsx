import type { ReactNode } from "react";
import { useMemo } from "react";
import type { PermissionCode } from "@airpart/api-types";
import { usePermission } from "./usePermission";

export interface PermissionGateProps {
  /** Single permission required to access children */
  permission?: PermissionCode;
  /** Multiple permissions list to evaluate */
  permissions?: PermissionCode[];
  /** When true, user must possess all permissions. When false, having any permission grants access. Default: false */
  requireAll?: boolean;
  /** Optional fallback node rendered when permission check fails */
  fallback?: ReactNode;
  /** Content to render if permission is granted */
  children: ReactNode;
}

export function PermissionGate({
  permission,
  permissions,
  requireAll = false,
  fallback = null,
  children,
}: PermissionGateProps) {
  const { hasPermission, hasAnyPermission } = usePermission();

  const isAuthorized = useMemo(() => {
    // 1. Single permission check
    if (permission) {
      return hasPermission(permission);
    }

    // 2. Multiple permissions check
    if (permissions && permissions.length > 0) {
      return requireAll
        ? permissions.every((code) => hasPermission(code))
        : hasAnyPermission(permissions);
    }

    // If no permission requirements specified, grant access by default
    return true;
  }, [permission, permissions, requireAll, hasPermission, hasAnyPermission]);

  if (!isAuthorized) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
}