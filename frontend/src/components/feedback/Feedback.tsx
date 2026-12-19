import type { ReactNode } from "react";
import { Icon, type IconName } from "../icons";

export function DemoNotice({ children }: { children?: ReactNode }) {
  return (
    <div className="demo-notice" role="note">
      <span className="demo-notice-icon">
        <Icon name="alert" size={18} />
      </span>
      <div>
        <strong>حالت پیش‌نمایش</strong>
        <p>
          {children ??
            "API این ماژول در بک‌اند هنوز فعال نشده است؛ تغییرات فعلاً در حافظه مرورگر نگه‌داری می‌شوند."}
        </p>
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  icon = "package",
  action,
}: {
  title: string;
  description: string;
  icon?: IconName;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <span className="empty-state-icon">
        <Icon name={icon} size={28} />
      </span>
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

export function ErrorState({
  title = "خطا در دریافت اطلاعات",
  description,
  onRetry,
}: {
  title?: string;
  description: string;
  onRetry?: () => void;
}) {
  return (
    <div className="error-state" role="alert">
      <span className="empty-state-icon">
        <Icon name="alert" size={28} />
      </span>
      <h3>{title}</h3>
      <p>{description}</p>
      {onRetry ? (
        <button type="button" className="button button-secondary" onClick={onRetry}>
          <Icon name="refresh" size={16} />
          تلاش دوباره
        </button>
      ) : null}
    </div>
  );
}

export function LoadingState({ label = "در حال دریافت اطلاعات…" }: { label?: string }) {
  return (
    <div className="loading-state" role="status">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
