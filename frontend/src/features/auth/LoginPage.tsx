import { useState, type FormEvent } from "react";
import { Icon } from "../../components/icons";
import { ApiError } from "../../lib/http";
import { navigate } from "../../lib/router";
import { useAuth } from "./AuthContext";

function toLoginErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return "نام کاربری یا رمز عبور نادرست است.";
    if (error.status >= 500) return "خطای سرور. لطفاً بعداً دوباره تلاش کنید.";
    return error.message;
  }
  return "ارتباط با سرور برقرار نشد. اتصال شبکه را بررسی کنید.";
}

const FEATURES = [
  "کاتالوگ یکپارچه قطعات و شماره‌های فنی هوانوردی",
  "کنترل موجودی، اصلاح و جابه‌جایی بین آشیانه‌ها",
  "دسترسی نقش‌محور همراه با ثبت کامل لاگ ممیزی",
] as const;

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      await login(username.trim(), password);
      navigate("/dashboard");
    } catch (err) {
      setError(toLoginErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-visual" aria-label="معرفی سامانه">
        <div className="login-visual-content">
          <div className="login-brand">
            <span className="brand-mark">
              <Icon name="plane" size={20} />
            </span>
            <span>AirPart ERP · سامانه عملیات هوانوردی</span>
          </div>
          <h1>
            مدیریت یکپارچه <span>قطعات، انبار و فروش</span> هوانوردی
          </h1>
          <p className="login-visual-copy">
            دسترسی نقش‌محور به فرآیندهای عملیاتی، از کاتالوگ قطعات و موجودی آشیانه‌ها تا صدور
            فاکتور و تأیید مالی.
          </p>
          <ul className="login-features" style={{ listStyle: "none", padding: 0, margin: 0 }}>
            {FEATURES.map((feature) => (
              <li className="login-feature" key={feature}>
                <span className="login-feature-icon">
                  <Icon name="check" size={15} />
                </span>
                {feature}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="login-form-side">
        <div className="login-card">
          <h2>ورود به سامانه</h2>
          <p className="muted">سامانه‌ی داخلی AirPart</p>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            {error ? (
              <p className="login-error" role="alert">
                {error}
              </p>
            ) : null}

            <div className="field">
              <label htmlFor="username">نام کاربری</label>
              <input
                id="username"
                name="username"
                className="input ltr"
                autoComplete="username"
                autoFocus
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                disabled={submitting}
                placeholder="نام کاربری سازمانی"
              />
            </div>

            <div className="field">
              <label htmlFor="password">رمز عبور</label>
              <input
                id="password"
                name="password"
                type="password"
                className="input ltr"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                disabled={submitting}
                placeholder="رمز عبور"
              />
            </div>

            <button
              type="submit"
              className="button button-primary button-block"
              disabled={submitting || !username.trim() || !password}
            >
              {submitting ? "در حال ورود…" : "ورود"}
              {!submitting ? <Icon name="arrowLeft" size={16} /> : null}
            </button>
          </form>

          <div className="demo-accounts">
            <span className="demo-accounts-title">راهنمای ورود</span>
            <p className="field-hint" style={{ marginTop: 6 }}>
              نام کاربری و رمز عبور سازمانی خود را وارد کنید. در صورت فراموشی رمز با مدیر سامانه
              تماس بگیرید.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
