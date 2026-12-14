import { LoginPage } from "./features/auth/LoginPage";
import { useAuth } from "./features/auth/AuthContext";
import { usePathname } from "./lib/router";
import { DashboardPage } from "./pages/DashboardPage";
import { SecuritySettingsPage } from "./pages/SecuritySettingsPage";
import { ProtectedRoute } from "./features/auth/ProtectedRoute";

export function App() {
  const { status } = useAuth();
  const pathname = usePathname();

  if (status === "loading") {
    return <main role="status" className="centered">در حال بارگذاری…</main>;
  }

  if (status === "anonymous") {
    return <LoginPage />;
  }

  if (pathname === "/settings/security") {
    return (
      <ProtectedRoute
      permission="security.manage_settings"
      unauthenticatedRedirectTo="/login"
      redirectTo="/"
      >
        <SecuritySettingsPage />;
      </ProtectedRoute>
    );
  }

  return (
    <ProtectedRoute unauthenticatedRedirectTo="/login">
      <DashboardPage />;
    </ProtectedRoute>
  )
}
