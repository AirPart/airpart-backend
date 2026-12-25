import { useEffect, type ReactNode } from "react";
import type { PermissionCode } from "@airpart/api-types";
import { useAuth } from "./AuthContext";
import { usePermission } from "./usePermission";
import { navigate } from "../../lib/router";

export interface ProtectedRouteProps {
  children: ReactNode;
  permission?: PermissionCode;
  permissions?: PermissionCode[];
  requireAll?: boolean;
  fallback?: ReactNode;
  redirectTo?: string;
  unauthenticatedRedirectTo?: string;
}

export function ProtectedRoute({
  children,
  permission,
  permissions,
  requireAll = false,
  fallback = <div role="alert">دسترسی به این بخش از سامانه برای شما مجاز نیست.</div>,
  redirectTo,
  unauthenticatedRedirectTo,
}: ProtectedRouteProps): ReactNode {
  const { status, user } = useAuth();
  const { hasPermission, hasAnyPermission } = usePermission();

  const isAuthenticated = status === "authenticated" && Boolean(user);

  let isAuthorized = true;
  if (permission) {
    isAuthorized = hasPermission(permission);
  } else if (permissions && permissions.length > 0) {
    isAuthorized = requireAll
      ? permissions.every((p) => hasPermission(p))
      : hasAnyPermission(permissions);
  }

  useEffect(() => {
    if (status === "loading") {
      return;
    }

    if (!isAuthenticated && unauthenticatedRedirectTo) {
      navigate(unauthenticatedRedirectTo);
      return;
    }

    if (isAuthenticated && !isAuthorized && redirectTo) {
      navigate(redirectTo);
    }
  }, [status, isAuthenticated, isAuthorized, redirectTo, unauthenticatedRedirectTo]);

  if (status === "loading") {
    return <div role="status">در حال بارگذاری…</div>;
  }

  if (!isAuthenticated) {
    return null;
  }

  if (!isAuthorized) {
    return fallback;
  }

  return children;
}