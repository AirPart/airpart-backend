import { useEffect, useState, type ReactNode } from "react";
import { Icon } from "../components/icons";
import { useAuth } from "../features/auth/AuthContext";
import { usePermission } from "../features/auth/usePermission";
import { roleTitle } from "../features/authz/roles-catalog";
import { navigate, usePathname } from "../lib/router";
import { canSeeNavItem, findNavItem, NAV_GROUPS } from "./navigation";

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const { hasPermission } = usePermission();
  const pathname = usePathname();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    setSidebarOpen(false);
  }, [pathname]);

  const currentItem = findNavItem(pathname);
  const pageTitle = currentItem?.label ?? "صفحه یافت نشد";
  const initials = user?.username.slice(0, 2).toUpperCase() ?? "AP";

  const handleNavigate = (path: string) => {
    navigate(path);
    setSidebarOpen(false);
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      {sidebarOpen ? (
        <div
          className="mobile-overlay"
          role="presentation"
          onClick={() => setSidebarOpen(false)}
        />
      ) : null}

      <aside className={`sidebar${sidebarOpen ? " open" : ""}`}>
        <div className="sidebar-brand">
          <span className="brand-mark">
            <Icon name="plane" size={21} />
          </span>
          <div className="brand-copy">
            <strong>AirPart</strong>
            <span>سامانه ERP هوانوردی</span>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="ناوبری اصلی">
          {NAV_GROUPS.map((group) => {
            const visibleItems = group.items.filter((item) =>
              canSeeNavItem(item, hasPermission),
            );
            if (visibleItems.length === 0) return null;

            return (
              <div className="nav-group" key={group.label}>
                <span className="nav-group-label">{group.label}</span>
                {visibleItems.map((item) => {
                  const active =
                    pathname === item.path ||
                    (pathname === "/" && item.path === "/dashboard");
                  return (
                    <button
                      type="button"
                      key={item.path}
                      className={`nav-item${active ? " active" : ""}`}
                      onClick={() => handleNavigate(item.path)}
                      aria-current={active ? "page" : undefined}
                    >
                      <span className="nav-icon">
                        <Icon name={item.icon} size={18} />
                      </span>
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <span className="avatar">{initials}</span>
          <div className="sidebar-user-copy">
            <strong>{user?.username}</strong>
            <span>{roleTitle(user?.role)} · {user?.domain}</span>
          </div>
        </div>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="topbar-start">
            <button
              type="button"
              className="icon-button menu-toggle"
              aria-label="باز کردن منو"
              onClick={() => setSidebarOpen(true)}
            >
              <Icon name="menu" size={20} />
            </button>
            <div className="breadcrumb">
              <span>AirPart</span>
              <Icon name="chevronLeft" size={13} />
              <strong>{pageTitle}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <span className="domain-badge">
              <Icon name="building" size={14} />
              {user?.domain}
            </span>
            <div className="user-pill">
              <span className="avatar">{initials}</span>
              <div className="user-pill-copy">
                <strong>{user?.username}</strong>
                <span>{roleTitle(user?.role)}</span>
              </div>
            </div>
            <button type="button" className="button button-secondary button-sm" onClick={handleLogout}>
              <Icon name="logout" size={15} />
              خروج
            </button>
          </div>
        </header>

        <main className="content">{children}</main>
      </div>
    </div>
  );
}
