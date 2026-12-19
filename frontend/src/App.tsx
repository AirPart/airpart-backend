import { useEffect } from "react";
import { LoginPage } from "./features/auth/LoginPage";
import { useAuth } from "./features/auth/AuthContext";
import { navigate, usePathname } from "./lib/router";
import { DashboardPage } from "./pages/DashboardPage";
import { SecuritySettingsPage } from "./pages/SecuritySettingsPage";
import { ProtectedRoute } from "./features/auth/ProtectedRoute";
import { InventoryPage } from "./features/inventory/InventoryPage";
import { SalesInvoicePage } from "./features/sales/SalesInvoicePage";

export function App() {
  const { status } = useAuth();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous" && pathname !== "/login") {
      navigate("/login");
    }
  }, [status, pathname]);

  if (status === "loading") {
    return <main role="status" className="centered">در حال بارگذاری…</main>;
  }

  if (status === "anonymous") {
    return <LoginPage />;
  }

  if (pathname === "/settings/security") {
    return (
      <ProtectedRoute
      permission="security:manage_settings"
      unauthenticatedRedirectTo="/login"
      redirectTo="/"
      >
        <SecuritySettingsPage />;
      </ProtectedRoute>
    );
  }

  if (pathname === "/inventory") {
    return (
      <ProtectedRoute
        permission="inventory:view"
        unauthenticatedRedirectTo="/login"
        redirectTo="/"
      >
        <InventoryPage />
      </ProtectedRoute>
    );
  }

  if (pathname === "/sales/invoices") {
    return (
      <ProtectedRoute
        permission="sales:manage"
        unauthenticatedRedirectTo="/login"
        redirectTo="/"
      >
        <SalesInvoicePage />
      </ProtectedRoute>
    );
  }

  return (
    <ProtectedRoute unauthenticatedRedirectTo="/login">
      <DashboardPage />;
    </ProtectedRoute>
  )
}
