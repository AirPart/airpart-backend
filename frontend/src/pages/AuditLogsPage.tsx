import { useEffect, useState } from "react";
import type { AuthAuditLogDto, PaginatedResponseDto } from "@airpart/api-types";
import { Badge } from "../components/ui/Badge";
import { EmptyState, ErrorState, LoadingState } from "../components/feedback/Feedback";
import { Icon } from "../components/icons";
import { Modal } from "../components/ui/Modal";
import { PageHeader } from "../components/ui/PageHeader";
import {
  AUDIT_EVENT_LABELS,
  AUDIT_EVENT_OPTIONS,
  fetchAuditLogs,
  type AuditLogFilters,
} from "../features/audit/audit-api";
import { auditEventTone } from "../features/audit/audit-labels";
import { ApiError } from "../lib/http";
import { formatDateTime, formatNumber } from "../lib/format";

interface DraftFilters {
  eventType: string;
  user: string;
  dateFrom: string;
  dateTo: string;
}

const EMPTY_DRAFT: DraftFilters = { eventType: "", user: "", dateFrom: "", dateTo: "" };
const PAGE_SIZE = 10;

export function AuditLogsPage() {
  const [draft, setDraft] = useState<DraftFilters>(EMPTY_DRAFT);
  const [filters, setFilters] = useState<AuditLogFilters>({
    page: 1,
    pageSize: PAGE_SIZE,
  });
  const [data, setData] = useState<PaginatedResponseDto<AuthAuditLogDto> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedLog, setSelectedLog] = useState<AuthAuditLogDto | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetchAuditLogs(filters, controller.signal)
      .then((response) => {
        if (!controller.signal.aborted) setData(response);
      })
      .catch((caught: unknown) => {
        if (controller.signal.aborted) return;
        if (caught instanceof ApiError && caught.status === 403) {
          setError("شما مجوز مشاهده لاگ ممیزی را ندارید.");
          return;
        }
        setError(
          caught instanceof ApiError
            ? caught.message
            : "ارتباط با سرور برقرار نشد. دوباره تلاش کنید.",
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [filters, reloadKey]);

  const totalPages = Math.max(1, Math.ceil((data?.count ?? 0) / PAGE_SIZE));
  const currentPage = filters.page ?? 1;

  const applyFilters = () => {
    setFilters({
      eventType: draft.eventType || undefined,
      user: draft.user.trim() || undefined,
      dateFrom: draft.dateFrom || undefined,
      dateTo: draft.dateTo || undefined,
      page: 1,
      pageSize: PAGE_SIZE,
    });
  };

  const resetFilters = () => {
    setDraft(EMPTY_DRAFT);
    setFilters({ page: 1, pageSize: PAGE_SIZE });
  };

  const goToPage = (page: number) => {
    setFilters((current) => ({ ...current, page }));
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Security Audit"
        title="لاگ ممیزی امنیتی"
        subtitle="مشاهده رخدادهای ورود، تغییر رمز و تخصیص نقش کاربران"
        actions={
          <>
            <Badge tone="success" dot>اتصال مستقیم به API</Badge>
            <button
              type="button"
              className="button button-secondary button-sm"
              onClick={() => setReloadKey((value) => value + 1)}
            >
              <Icon name="refresh" size={14} />
              به‌روزرسانی
            </button>
          </>
        }
      />

      <section className="panel">
        <form
          className="panel-body"
          onSubmit={(event) => {
            event.preventDefault();
            applyFilters();
          }}
        >
          <div className="audit-filter-grid">
            <div className="field">
              <label htmlFor="audit-event-type">نوع رویداد</label>
              <select
                id="audit-event-type"
                className="input"
                value={draft.eventType}
                onChange={(event) => setDraft({ ...draft, eventType: event.target.value })}
              >
                <option value="">همه رویدادها</option>
                {AUDIT_EVENT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="audit-user">کاربر</label>
              <input
                id="audit-user"
                className="input"
                value={draft.user}
                onChange={(event) => setDraft({ ...draft, user: event.target.value })}
                placeholder="نام کاربری یا شناسه"
              />
            </div>
            <div className="field">
              <label htmlFor="audit-date-from">از تاریخ</label>
              <input
                id="audit-date-from"
                type="date"
                className="input"
                value={draft.dateFrom}
                onChange={(event) => setDraft({ ...draft, dateFrom: event.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="audit-date-to">تا تاریخ</label>
              <input
                id="audit-date-to"
                type="date"
                className="input"
                value={draft.dateTo}
                onChange={(event) => setDraft({ ...draft, dateTo: event.target.value })}
              />
            </div>
            <div className="audit-filter-actions">
              <button type="submit" className="button button-primary button-sm">
                <Icon name="filter" size={14} />
                اعمال فیلتر
              </button>
              <button
                type="button"
                className="button button-ghost button-sm"
                onClick={resetFilters}
              >
                پاک‌کردن
              </button>
            </div>
          </div>
        </form>
      </section>

      <section className="panel">
        <header className="panel-header">
          <div>
            <h2 className="panel-title">رخدادهای امنیتی</h2>
            <p className="panel-subtitle">نتایج مستقیماً از endpoint ممیزی خوانده می‌شوند</p>
          </div>
          <Icon name="activity" size={18} />
        </header>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState description={error} onRetry={() => setReloadKey((value) => value + 1)} />
        ) : !data || data.results.length === 0 ? (
          <EmptyState
            title="رخدادی ثبت نشده است"
            description="با فیلترهای فعلی رخدادی پیدا نشد. فیلترها را تغییر دهید."
            icon="activity"
          />
        ) : (
          <>
            <div className="audit-summary">
              <span>
                مجموع رخدادها: <strong>{formatNumber(data.count)}</strong>
              </span>
              <span>
                صفحه {formatNumber(currentPage)} از {formatNumber(totalPages)}
              </span>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>زمان</th>
                    <th>رویداد</th>
                    <th>کاربر</th>
                    <th>IP</th>
                    <th>User-Agent</th>
                    <th>عملیات</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((log) => (
                    <tr key={log.id}>
                      <td>{formatDateTime(log.timestamp)}</td>
                      <td>
                        <Badge tone={auditEventTone(log.event_type)}>
                          {AUDIT_EVENT_LABELS[log.event_type] ?? log.event_type}
                        </Badge>
                      </td>
                      <td>{log.username ?? "سیستمی / ناشناس"}</td>
                      <td>
                        <span className="part-number">{log.ip_address ?? "—"}</span>
                      </td>
                      <td>
                        <span className="cell-sub">{log.user_agent ?? "—"}</span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="button button-ghost button-sm"
                          onClick={() => setSelectedLog(log)}
                        >
                          <Icon name="eye" size={14} />
                          جزئیات
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>صفحه {formatNumber(currentPage)} از {formatNumber(totalPages)}</span>
              <div className="pagination-actions">
                <button
                  type="button"
                  className="button button-secondary button-sm"
                  disabled={currentPage <= 1}
                  onClick={() => goToPage(currentPage - 1)}
                >
                  <Icon name="chevronRight" size={14} />
                  قبلی
                </button>
                <button
                  type="button"
                  className="button button-secondary button-sm"
                  disabled={currentPage >= totalPages}
                  onClick={() => goToPage(currentPage + 1)}
                >
                  بعدی
                  <Icon name="chevronLeft" size={14} />
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      <Modal
        open={Boolean(selectedLog)}
        title="جزئیات رخداد امنیتی"
        description={selectedLog ? `شناسه ${selectedLog.id}` : undefined}
        onClose={() => setSelectedLog(null)}
        size="lg"
      >
        {selectedLog ? (
          <>
            <dl className="detail-grid">
              <dt>نوع رویداد</dt>
              <dd>{AUDIT_EVENT_LABELS[selectedLog.event_type] ?? selectedLog.event_type}</dd>
              <dt>کاربر</dt>
              <dd>{selectedLog.username ?? "سیستمی / ناشناس"}</dd>
              <dt>زمان</dt>
              <dd>{formatDateTime(selectedLog.timestamp)}</dd>
              <dt>IP</dt>
              <dd className="ltr">{selectedLog.ip_address ?? "—"}</dd>
              <dt>User-Agent</dt>
              <dd className="ltr">{selectedLog.user_agent ?? "—"}</dd>
            </dl>
            <span className="field-hint">Metadata</span>
            <pre className="code-block">
              {JSON.stringify(selectedLog.metadata ?? {}, null, 2)}
            </pre>
          </>
        ) : null}
      </Modal>
    </div>
  );
}
