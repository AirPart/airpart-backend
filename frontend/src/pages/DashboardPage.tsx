import { useAuth } from "../features/auth/AuthContext";
import { PermissionGate } from "../features/auth/PermissionGate";
import { navigate } from "../lib/router";

export function DashboardPage() {
  const { user, logout } = useAuth();

  return (
    <main className="page" style={{ padding: "1.5rem" }}>
      <header className="topbar" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
        <h1>داشبورد عملیات هوایی</h1>

        <div className="topbar-actions" style={{ display: "flex", gap: "0.5rem" }}>
          <PermissionGate permission="inventory:view">
            <button
              type="button"
              data-testid="nav-inventory-btn"
              onClick={() => navigate("/inventory")}
            >
              📦 انبار قطعات
            </button>
          </PermissionGate>

          <PermissionGate permission="sales:manage">
            <button
              type="button"
              data-testid="nav-sales-btn"
              onClick={() => navigate("/sales/invoices")}
            >
              🧾 صدور فاکتور
            </button>
          </PermissionGate>

          <button type="button" onClick={() => navigate("/settings/security")}>
            تنظیمات امنیتی
          </button>

          <button type="button" onClick={logout}>
            خروج
          </button>
        </div>
      </header>

      <section className="card" style={{ background: "#fff", padding: "1.5rem", borderRadius: "8px", border: "1px solid #e2e8f0" }}>
        <h2>اطلاعات کاربر جاری</h2>

        <dl style={{ display: "grid", gridTemplateColumns: "120px 1fr", rowGap: "0.5rem" }}>
          <dt>نام کاربری:</dt>
          <dd>{user?.username}</dd>

          <dt>ایمیل:</dt>
          <dd>{user?.email}</dd>

          <dt>نقش:</dt>
          <dd>{user?.role}</dd>

          <dt>دامنه:</dt>
          <dd>{user?.domain}</dd>
        </dl>
      </section>
    </main>
  );
}
