import { useState, type FormEvent } from "react";
import type { AuthzRoleName } from "@airpart/api-types";
import { Badge } from "../components/ui/Badge";
import { DemoNotice } from "../components/feedback/Feedback";
import { Icon } from "../components/icons";
import { PageHeader } from "../components/ui/PageHeader";
import { useToast } from "../components/ui/Toast";
import { assignUserRole } from "../features/authz/roles-api";
import {
  PERMISSION_LABELS,
  ROLE_CATALOG,
} from "../features/authz/roles-catalog";
import { ApiError } from "../lib/http";

export function RolesPage() {
  const { notify } = useToast();
  const [userId, setUserId] = useState("");
  const [roleName, setRoleName] = useState<AuthzRoleName>("SALES");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const parsedId = Number(userId);

    if (!Number.isInteger(parsedId) || parsedId <= 0) {
      setError("شناسه کاربر باید یک عدد صحیح مثبت باشد.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setResult(null);

    try {
      const response = await assignUserRole(parsedId, roleName);
      const message = `نقش ${response.role_name} به کاربر ${response.user_id} اختصاص یافت.`;
      setResult(message);
      notify(message);
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "تخصیص نقش انجام نشد. دوباره تلاش کنید.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Identity & Access"
        title="نقش‌ها و مجوزهای دسترسی"
        subtitle="کاتالوگ نقش‌های RBAC و تخصیص نقش واقعی به کاربران"
        actions={<Badge tone="info" dot>کنترل دسترسی مبتنی بر نقش</Badge>}
      />

      <DemoNotice>
        کاتالوگ نقش‌ها از سیاست‌های RBAC پروژه خوانده شده است. تخصیص نقش به‌صورت واقعی روی
        `POST /api/authz/users/&lt;id&gt;/roles/` اجرا می‌شود، اما فهرست کاربران هنوز API
        اختصاصی ندارد؛ شناسه کاربر را دستی وارد کنید.
      </DemoNotice>

      <div className="role-layout">
        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">تخصیص نقش به کاربر</h2>
              <p className="panel-subtitle">نیازمند مجوز roles:assign</p>
            </div>
            <Icon name="shield" size={18} />
          </header>
          <div className="panel-body">
            <form className="invoice-form" onSubmit={handleSubmit}>
              <div className="field">
                <label htmlFor="role-user-id">شناسه عددی کاربر</label>
                <input
                  id="role-user-id"
                  type="number"
                  min={1}
                  className="input ltr"
                  value={userId}
                  onChange={(event) => setUserId(event.target.value)}
                  placeholder="مثال: 2"
                  required
                />
                <span className="field-hint">
                  شناسه در پاسخ /api/me یا لاگ ممیزی قابل مشاهده است.
                </span>
              </div>
              <div className="field">
                <label htmlFor="role-name">نقش</label>
                <select
                  id="role-name"
                  className="input"
                  value={roleName}
                  onChange={(event) => setRoleName(event.target.value as AuthzRoleName)}
                >
                  {ROLE_CATALOG.map((role) => (
                    <option key={role.name} value={role.name}>
                      {role.title} ({role.name})
                    </option>
                  ))}
                </select>
              </div>
              {error ? (
                <div className="alert alert-error" role="alert">
                  <Icon name="alert" size={17} />
                  <span>{error}</span>
                </div>
              ) : null}
              {result ? (
                <div className="alert alert-success" role="status">
                  <Icon name="check" size={17} />
                  <span>{result}</span>
                </div>
              ) : null}
              <button type="submit" className="button button-primary" disabled={submitting}>
                <Icon name="shield" size={16} />
                {submitting ? "در حال ارسال..." : "تخصیص نقش"}
              </button>
            </form>
          </div>
        </section>

        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">نقش‌های سامانه</h2>
              <p className="panel-subtitle">{ROLE_CATALOG.length} نقش اصلی در سیاست دسترسی</p>
            </div>
            <Icon name="users" size={18} />
          </header>
          <div className="panel-body">
            <div className="role-cards">
              {ROLE_CATALOG.map((role) => (
                <article className="role-card" key={role.name}>
                  <div className="role-card-head">
                    <div>
                      <h3>{role.title}</h3>
                      <span className="part-number">{role.name}</span>
                    </div>
                    <Badge tone={role.tone} dot>{role.permissions.length} مجوز</Badge>
                  </div>
                  <p>{role.description}</p>
                  <div className="role-permission-list">
                    {role.permissions.map((permission) => (
                      <span className="chip" key={permission}>
                        <Icon name="check" size={12} />
                        {PERMISSION_LABELS[permission] ?? permission}
                      </span>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
