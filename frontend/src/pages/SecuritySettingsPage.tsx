import { Icon } from "../components/icons";
import { Badge } from "../components/ui/Badge";
import { PageHeader } from "../components/ui/PageHeader";
import { ChangePasswordForm } from "../features/security/ChangePasswordForm";
import { useAuth } from "../features/auth/AuthContext";
import { roleTitle } from "../features/authz/roles-catalog";
import { formatDateTime } from "../lib/format";
import { navigate } from "../lib/router";

export function SecuritySettingsPage() {
  const { user } = useAuth();

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Account Security"
        title="تنظیمات امنیتی"
        subtitle="مدیریت رمز عبور و وضعیت امنیتی حساب کاربری"
        actions={
          <button
            type="button"
            className="button button-secondary button-sm"
            onClick={() => navigate("/dashboard")}
          >
            <Icon name="arrowLeft" size={15} />
            بازگشت به داشبورد
          </button>
        }
      />

      <div className="security-grid">
        <ChangePasswordForm />

        <aside className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">وضعیت حساب کاربری</h2>
              <p className="panel-subtitle">اطلاعات نشست و دسترسی فعلی</p>
            </div>
            <Icon name="shield" size={18} />
          </header>
          <div className="panel-body">
            <dl className="detail-grid">
              <dt>نام کاربری</dt>
              <dd>{user?.username ?? "—"}</dd>
              <dt>نقش</dt>
              <dd>{roleTitle(user?.role)}</dd>
              <dt>دامنه سازمانی</dt>
              <dd>{user?.domain ?? "—"}</dd>
              <dt>وضعیت رمز عبور</dt>
              <dd>
                <Badge tone="success" dot>قابل تغییر توسط شما</Badge>
              </dd>
              <dt>آخرین بررسی</dt>
              <dd>{formatDateTime(new Date().toISOString())}</dd>
            </dl>
            <p className="field-hint">
              پس از تغییر موفق رمز عبور، از رمز جدید برای ورودهای بعدی استفاده کنید. حداقل طول
              رمز جدید ۸ کاراکتر است.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
