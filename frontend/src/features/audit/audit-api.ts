import type { AuthAuditLogDto, PaginatedResponseDto } from "@airpart/api-types";
import { api } from "../../lib/api-client";

export interface AuditLogFilters {
  eventType?: string;
  user?: string;
  dateFrom?: string;
  dateTo?: string;
  page?: number;
  pageSize?: number;
}

export const AUDIT_EVENT_OPTIONS = [
  { value: "login_success", label: "ورود موفق" },
  { value: "login_failed", label: "ورود ناموفق" },
  { value: "password_changed", label: "تغییر رمز عبور" },
  { value: "password_change_failed", label: "تلاش ناموفق تغییر رمز" },
  { value: "role_assigned", label: "تخصیص نقش" },
] as const;

export const AUDIT_EVENT_LABELS: Record<string, string> = Object.fromEntries(
  AUDIT_EVENT_OPTIONS.map((option) => [option.value, option.label]),
);

export function fetchAuditLogs(
  filters: AuditLogFilters,
  signal?: AbortSignal,
): Promise<PaginatedResponseDto<AuthAuditLogDto>> {
  const params = new URLSearchParams();
  if (filters.eventType) params.set("event_type", filters.eventType);
  if (filters.user) params.set("user", filters.user);
  if (filters.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters.dateTo) params.set("date_to", filters.dateTo);
  params.set("page", String(filters.page ?? 1));
  params.set("page_size", String(filters.pageSize ?? 10));

  return api.get<PaginatedResponseDto<AuthAuditLogDto>>(
    `/auth/audit-logs?${params.toString()}`,
    { signal },
  );
}
