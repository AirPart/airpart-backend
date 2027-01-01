import { useEffect, type ReactNode } from "react";
import { ToastProvider } from "./components/ui/Toast";
import { LoginPage } from "./features/auth/LoginPage";
import { useAuth } from "./features/auth/AuthContext";
import { ProtectedRoute } from "./features/auth/ProtectedRoute";
import { FinanceApprovalsPage } from "./features/finance/FinanceApprovalsPage";
import { InboundReceiptsPage } from "./features/inbound-receipts/InboundReceiptsPage";
import { InventoryPage } from "./features/inventory/InventoryPage";
import { WarehousesPage } from "./features/warehouses/WarehousesPage";
import { PartsPage } from "./features/parts/PartsPage";
import { SalesInvoicePage } from "./features/sales/SalesInvoicePage";
import { AppShell } from "./layouts/AppShell";
import { navigate, usePathname } from "./lib/router";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RolesPage } from "./pages/RolesPage";
import { SecuritySettingsPage } from "./pages/SecuritySettingsPage";

function guarded(
  page: ReactNode,
  options: {
    permission?: Parameters<typeof ProtectedRoute>[0]["permission"];
    permissions?: Parameters<typeof ProtectedRoute>[0]["permissions"];
  } = {},
) {
  return (
    <ProtectedRoute
      permission={options.permission}
      permissions={options.permissions}
      unauthenticatedRedirectTo="/login"
      redirectTo="/"
    >
      {page}
    </ProtectedRoute>
  );
}

export function App() {
  const { status } = useAuth();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous" && pathname !== "/login") {
      navigate("/login");
    }
    if (status === "authenticated" && pathname === "/login") {
      navigate("/dashboard");
    }
  }, [status, pathname]);

  if (status === "loading") {
    return (
      <main role="status" className="centered">
        <div className="loading-state">در حال بارگذاری…</div>
      </main>
    );
  }

  if (status === "anonymous") {
    return <LoginPage />;
  }

  let page: ReactNode;

  switch (pathname) {
    case "/":
    case "/dashboard":
    case "/login":
      page = <DashboardPage />;
      break;
    case "/parts":
      page = guarded(<PartsPage />, { permission: "parts:read" });
      break;
    case "/inventory":
      page = guarded(<InventoryPage />, { permission: "inventory:view" });
      break;
    case "/inventory/warehouses":
      page = guarded(<WarehousesPage />, { permission: "inventory:view" });
      break;
    case "/inventory/inbound-receipts":
      page = guarded(<InboundReceiptsPage />, { permission: "inventory:view" });
      break;
    case "/sales/invoices":
      page = guarded(<SalesInvoicePage />, {
        permissions: ["sales:manage", "invoice:read"],
      });
      break;
    case "/finance/approvals":
      page = guarded(<FinanceApprovalsPage />, { permission: "finance:approve" });
      break;
    case "/admin/users-roles":
      page = guarded(<RolesPage />, { permission: "roles:assign" });
      break;
    case "/audit-logs":
      page = guarded(<AuditLogsPage />, { permission: "audit:view" });
      break;
    case "/settings/security":
      page = guarded(<SecuritySettingsPage />, { permission: "security:manage_settings" });
      break;
    default:
      page = <NotFoundPage />;
  }

  return (
    <ToastProvider>
      <AppShell>{page}</AppShell>
    </ToastProvider>
  );
}
