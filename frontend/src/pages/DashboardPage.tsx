import { Badge } from "../components/ui/Badge";
import { Icon } from "../components/icons";
import { PageHeader } from "../components/ui/PageHeader";
import { StatCard } from "../components/ui/StatCard";
import { DEMO_INVOICES, DEMO_PARTS, INVOICE_STATUS_LABELS } from "../data/demo";
import { useAuth } from "../features/auth/AuthContext";
import { PermissionGate } from "../features/auth/PermissionGate";
import { roleTitle } from "../features/authz/roles-catalog";
import { formatCurrency, formatDateTime, formatNumber } from "../lib/format";
import { navigate } from "../lib/router";
import { invoiceStatusTone } from "../lib/status";

export function DashboardPage() {
  const { user } = useAuth();
  const lowStockCount = DEMO_PARTS.filter((part) => part.stock <= part.minStock).length;
  const inventoryValue = DEMO_PARTS.reduce(
    (total, part) => total + part.stock * part.unitPrice,
    0,
  );
  const pendingInvoices = DEMO_INVOICES.filter(
    (invoice) => invoice.status === "pending_approval",
  );
  const recentInvoices = DEMO_INVOICES.slice(0, 4);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="مرکز فرمان عملیات"
        title="داشبورد عملیات هوایی"
        subtitle="نمای کلی قطعات، موجودی انبار، فروش و وضعیت دسترسی کاربر جاری"
        actions={
          <Badge tone="success" dot>
            سامانه فعال
          </Badge>
        }
      />

      <section className="hero-card">
        <div className="hero-copy">
          <span className="eyebrow">AirPart ERP · Release 1</span>
          <h2>خوش آمدید، {user?.username}</h2>
          <p>
            دسترسی‌های شما بر اساس نقش {roleTitle(user?.role)} و دامنه {user?.domain} تنظیم شده
            است. از میان‌برهای زیر برای شروع عملیات استفاده کنید.
          </p>
          <div className="hero-actions">
            <PermissionGate permission="inventory:view">
              <button
                type="button"
                className="button button-secondary"
                data-testid="nav-inventory-btn"
                onClick={() => navigate("/inventory")}
              >
                <Icon name="warehouse" size={16} />
                انبار قطعات
              </button>
            </PermissionGate>
            <PermissionGate permission="sales:manage">
              <button
                type="button"
                className="button button-secondary"
                data-testid="nav-sales-btn"
                onClick={() => navigate("/sales/invoices")}
              >
                <Icon name="receipt" size={16} />
                صدور فاکتور
              </button>
            </PermissionGate>
            <PermissionGate permission="parts:read">
              <button
                type="button"
                className="button button-secondary"
                onClick={() => navigate("/parts")}
              >
                <Icon name="package" size={16} />
                کاتالوگ قطعات
              </button>
            </PermissionGate>
          </div>
        </div>
        <div className="hero-meta">
          <div className="hero-meta-row">
            <span>نقش</span>
            <strong>{roleTitle(user?.role)}</strong>
          </div>
          <div className="hero-meta-row">
            <span>دامنه</span>
            <strong>{user?.domain}</strong>
          </div>
          <div className="hero-meta-row">
            <span>سطح دسترسی</span>
            <strong>{user?.is_superuser ? "مدیر کل" : `${user?.permissions.length ?? 0} مجوز`}</strong>
          </div>
        </div>
      </section>

      <section className="stats-grid" aria-label="شاخص‌های عملیاتی">
        <StatCard
          label="قطعات فعال"
          value={formatNumber(DEMO_PARTS.length)}
          hint="در کاتالوگ Release 1"
          icon="package"
        />
        <StatCard
          label="ارزش موجودی"
          value={formatCurrency(inventoryValue)}
          hint="برآورد بر اساس قیمت واحد"
          icon="wallet"
          tone="info"
        />
        <StatCard
          label="هشدار موجودی کم"
          value={formatNumber(lowStockCount)}
          hint="نیازمند بازتأمین"
          icon="alert"
          tone="warning"
        />
        <StatCard
          label="فاکتور در انتظار تأیید"
          value={formatNumber(pendingInvoices.length)}
          hint="در صف بررسی مالی"
          icon="receipt"
          tone="success"
        />
      </section>

      <div className="dashboard-grid">
        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">دسترسی سریع</h2>
              <p className="panel-subtitle">فقط ماژول‌هایی نمایش داده می‌شوند که مجوز آن‌ها را دارید</p>
            </div>
            <Icon name="activity" size={18} />
          </header>
          <div className="panel-body">
            <div className="quick-actions-grid">
              <PermissionGate permission="parts:read">
                <button type="button" className="quick-action" onClick={() => navigate("/parts")}>
                  <span className="quick-action-icon">
                    <Icon name="package" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>قطعات هواپیما</strong>
                    <span>مشاهده و مدیریت کاتالوگ قطعات</span>
                  </span>
                </button>
              </PermissionGate>
              <PermissionGate permission="inventory:view">
                <button
                  type="button"
                  className="quick-action"
                  onClick={() => navigate("/inventory")}
                >
                  <span className="quick-action-icon">
                    <Icon name="warehouse" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>انبار و موجودی</strong>
                    <span>کنترل موجودی و آشیانه‌ها</span>
                  </span>
                </button>
              </PermissionGate>
              <PermissionGate permission="sales:manage">
                <button
                  type="button"
                  className="quick-action"
                  onClick={() => navigate("/sales/invoices")}
                >
                  <span className="quick-action-icon">
                    <Icon name="receipt" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>فاکتورهای فروش</strong>
                    <span>ثبت و پیگیری سفارش مشتریان</span>
                  </span>
                </button>
              </PermissionGate>
              <PermissionGate permission="finance:approve">
                <button
                  type="button"
                  className="quick-action"
                  onClick={() => navigate("/finance/approvals")}
                >
                  <span className="quick-action-icon">
                    <Icon name="wallet" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>تأیید مالی</strong>
                    <span>بررسی فاکتورهای در انتظار</span>
                  </span>
                </button>
              </PermissionGate>
              <PermissionGate permission="roles:assign">
                <button
                  type="button"
                  className="quick-action"
                  onClick={() => navigate("/admin/users-roles")}
                >
                  <span className="quick-action-icon">
                    <Icon name="users" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>مدیریت نقش‌ها</strong>
                    <span>تخصیص نقش به کاربران سامانه</span>
                  </span>
                </button>
              </PermissionGate>
              <PermissionGate permission="audit:view">
                <button
                  type="button"
                  className="quick-action"
                  onClick={() => navigate("/audit-logs")}
                >
                  <span className="quick-action-icon">
                    <Icon name="activity" size={17} />
                  </span>
                  <span className="quick-action-copy">
                    <strong>لاگ ممیزی</strong>
                    <span>رخدادهای ورود و تغییرات امنیتی</span>
                  </span>
                </button>
              </PermissionGate>
            </div>
          </div>
        </section>

        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">پروفایل و دسترسی</h2>
              <p className="panel-subtitle">اطلاعات حساب کاربری جاری</p>
            </div>
            <Icon name="user" size={18} />
          </header>
          <div className="panel-body">
            <div className="profile-list">
              <div className="profile-row">
                <span>نام کاربری</span>
                <strong>{user?.username}</strong>
              </div>
              <div className="profile-row">
                <span>ایمیل</span>
                <strong>{user?.email || "ثبت نشده"}</strong>
              </div>
              <div className="profile-row">
                <span>نقش</span>
                <strong>{roleTitle(user?.role)}</strong>
              </div>
              <div className="profile-row">
                <span>دامنه</span>
                <strong>{user?.domain}</strong>
              </div>
            </div>
            <div className="permission-cloud" aria-label="مجوزهای کاربر">
              {user?.permissions.slice(0, 8).map((permission) => (
                <span className="permission-code" key={permission}>
                  {permission}
                </span>
              ))}
            </div>
          </div>
        </section>
      </div>

      <section className="panel">
        <header className="panel-header">
          <div>
            <h2 className="panel-title">فاکتورهای اخیر</h2>
            <p className="panel-subtitle">نمونه‌ای از جریان فروش و وضعیت تأیید</p>
          </div>
          <PermissionGate permission="sales:manage">
            <button
              type="button"
              className="button button-secondary button-sm"
              onClick={() => navigate("/sales/invoices")}
            >
              مشاهده همه
              <Icon name="chevronLeft" size={14} />
            </button>
          </PermissionGate>
        </header>
        <div className="invoice-list">
          {recentInvoices.map((invoice) => (
            <div className="invoice-row" key={invoice.id}>
              <div className="invoice-row-main">
                <strong>{invoice.customer}</strong>
                <span>
                  {invoice.id} · {invoice.partNumber} · {formatDateTime(invoice.date)}
                </span>
              </div>
              <div className="invoice-row-side">
                <Badge tone={invoiceStatusTone(invoice.status)}>
                  {INVOICE_STATUS_LABELS[invoice.status]}
                </Badge>
                <span className="invoice-amount">{formatCurrency(invoice.total)}</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
