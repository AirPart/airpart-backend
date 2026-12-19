import { useState, type FormEvent } from "react";
import { Icon } from "../../components/icons";
import { ApiError } from "../../lib/http";
import {
  changePasswordRequest,
  type ChangePasswordErrorResponse,
} from "./security-api";

interface FieldErrors {
  old_password?: string;
  new_password?: string;
  general?: string;
}

export function ChangePasswordForm() {
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldErrors>({});

  const validate = (): boolean => {
    const nextErrors: FieldErrors = {};

    if (!oldPassword.trim()) {
      nextErrors.old_password = "رمز عبور فعلی الزامی است.";
    }
    if (!newPassword.trim()) {
      nextErrors.new_password = "رمز عبور جدید الزامی است.";
    } else if (newPassword.length < 8) {
      nextErrors.new_password = "رمز عبور جدید باید حداقل ۸ کاراکتر باشد.";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSuccessMessage(null);
    setErrors({});

    if (!validate()) {
      return;
    }

    setLoading(true);

    try {
      await changePasswordRequest({
        old_password: oldPassword,
        new_password: newPassword,
      });

      setSuccessMessage("رمز عبور شما با موفقیت به‌روزرسانی شد.");
      setOldPassword("");
      setNewPassword("");
    } catch (error) {
      if (error instanceof ApiError) {
        const payload = error.payload as ChangePasswordErrorResponse | undefined;

        if (error.status === 400 && payload) {
          setErrors({
            old_password: payload.old_password?.[0],
            new_password: payload.new_password?.[0],
            general:
              payload.detail ||
              payload.non_field_errors?.[0] ||
              (payload.old_password || payload.new_password
                ? undefined
                : "اطلاعات ارسالی نامعتبر است."),
          });
          return;
        }

        if (error.status === 401) {
          setErrors({
            general: "نشست شما منقضی شده است. لطفاً مجدداً وارد سیستم شوید.",
          });
          return;
        }

        setErrors({
          general:
            (payload && payload.detail) ||
            "خطایی در برقراری ارتباط با سرور رخ داده است.",
        });
      } else {
        setErrors({ general: "خطای ناشناخته رخ داده است." });
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="panel">
      <header className="panel-header">
        <div>
          <h2 className="panel-title">تغییر رمز عبور</h2>
          <p className="panel-subtitle">
            برای حفظ امنیت حساب، رمز عبور قوی و یکتا انتخاب کنید
          </p>
        </div>
        <Icon name="lock" size={18} />
      </header>
      <div className="panel-body">
        {successMessage ? (
          <div className="alert alert-success" role="status">
            <Icon name="check" size={17} />
            <span>{successMessage}</span>
          </div>
        ) : null}

        {errors.general ? (
          <div className="alert alert-error" role="alert">
            <Icon name="alert" size={17} />
            <span>{errors.general}</span>
          </div>
        ) : null}

        <form className="invoice-form" onSubmit={handleSubmit} noValidate>
          <div className="field">
            <label htmlFor="old_password">رمز عبور فعلی</label>
            <input
              id="old_password"
              type="password"
              autoComplete="current-password"
              className="input"
              value={oldPassword}
              onChange={(event) => setOldPassword(event.target.value)}
              disabled={loading}
              aria-invalid={Boolean(errors.old_password)}
            />
            {errors.old_password ? (
              <span className="input-error">{errors.old_password}</span>
            ) : null}
          </div>

          <div className="field">
            <label htmlFor="new_password">رمز عبور جدید</label>
            <input
              id="new_password"
              type="password"
              autoComplete="new-password"
              className="input"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              disabled={loading}
              aria-invalid={Boolean(errors.new_password)}
            />
            {errors.new_password ? (
              <span className="input-error">{errors.new_password}</span>
            ) : (
              <span className="field-hint">حداقل ۸ کاراکتر شامل حروف و اعداد</span>
            )}
          </div>

          <div className="form-actions">
            <button type="submit" className="button button-primary" disabled={loading}>
              <Icon name="shield" size={16} />
              {loading ? "در حال ذخیره‌سازی..." : "به‌روزرسانی کلمه عبور"}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
