import { Icon, type IconName } from "../icons";

export interface StatCardProps {
  label: string;
  value: string;
  hint?: string;
  icon: IconName;
  tone?: "primary" | "success" | "warning" | "info";
}

export function StatCard({ label, value, hint, icon, tone = "primary" }: StatCardProps) {
  return (
    <article className={`stat-card stat-${tone}`}>
      <div className="stat-icon">
        <Icon name={icon} size={22} />
      </div>
      <div className="stat-content">
        <span className="stat-label">{label}</span>
        <strong className="stat-value">{value}</strong>
        {hint ? <span className="stat-hint">{hint}</span> : null}
      </div>
    </article>
  );
}
