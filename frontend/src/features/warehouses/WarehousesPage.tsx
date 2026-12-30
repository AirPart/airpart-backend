import { useEffect, useMemo, useState } from "react";
import type { WarehouseDto } from "@airpart/api-types";
import { Badge } from "../../components/ui/Badge";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { PageHeader } from "../../components/ui/PageHeader";
import { ApiError } from "../../lib/http";
import { formatDateTime, formatNumber } from "../../lib/format";
import { usePermission } from "../auth/usePermission";
import { listWarehouses } from "./warehouse-api";

type StatusFilter = "all" | "active" | "inactive";

const FORBIDDEN_MESSAGE = "شما مجوز مشاهده انبارها را ندارید.";

export function WarehousesPage() {
  const { hasPermission } = usePermission();
  const canView = hasPermission("inventory:view");
  const [warehouses, setWarehouses] = useState<WarehouseDto[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (!canView) return;

    const controller = new AbortController();
    setLoading(true);
    setError(null);

    listWarehouses(undefined, controller.signal)
      .then((items) => {
        if (!controller.signal.aborted) setWarehouses(items);
      })
      .catch((caught: unknown) => {
        if (controller.signal.aborted) return;
        if (caught instanceof ApiError && caught.status === 403) {
          setError(FORBIDDEN_MESSAGE);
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
  }, [canView, reloadKey]);

  const filteredWarehouses = useMemo(() => {
    const query = search.trim().toLowerCase();
    return warehouses.filter((warehouse) => {
      const matchesQuery =
        !query ||
        warehouse.name.toLowerCase().includes(query) ||
        warehouse.address.toLowerCase().includes(query) ||
        String(warehouse.manager).includes(query);
      const matchesStatus =
        statusFilter === "all" ||
        (statusFilter === "active" ? warehouse.is_active : !warehouse.is_active);
      return matchesQuery && matchesStatus;
    });
  }, [warehouses, search, statusFilter]);

  const header = (
    <PageHeader
      eyebrow="Warehouse Management"
      title="فهرست انبارها"
      subtitle="مشاهده انبارهای فعال و غیرفعال و جستجو در اطلاعات آن‌ها"
      actions={
        canView ? (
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
        ) : null
      }
    />
  );

  if (!canView) {
    return (
      <div className="page-stack">
        {header}
        <section className="panel">
          <ErrorState title="دسترسی غیرمجاز" description={FORBIDDEN_MESSAGE} />
        </section>
      </div>
    );
  }

  return (
    <div className="page-stack">
      {header}

      <section className="panel">
        <div className="toolbar-panel">
          <div className="field search-field">
            <label htmlFor="warehouses-search">جستجوی انبار</label>
            <Icon name="search" size={16} />
            <input
              id="warehouses-search"
              className="input"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="نام، آدرس یا شناسه مدیر…"
            />
          </div>
          <div className="field">
            <label htmlFor="warehouses-status">وضعیت</label>
            <select
              id="warehouses-status"
              className="input"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
            >
              <option value="all">همه وضعیت‌ها</option>
              <option value="active">فعال</option>
              <option value="inactive">غیرفعال</option>
            </select>
          </div>
          <span className="chip">
            <Icon name="shield" size={13} />
            دسترسی انباردار
          </span>
        </div>

        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState
            description={error}
            onRetry={() => setReloadKey((value) => value + 1)}
          />
        ) : filteredWarehouses.length === 0 ? (
          <EmptyState
            title={
              warehouses.length === 0
                ? "انباری ثبت نشده است"
                : "انباری با این فیلترها پیدا نشد"
            }
            description={
              warehouses.length === 0
                ? "هنوز انباری در سامانه ثبت نشده است."
                : "عبارت جستجو یا فیلتر وضعیت را تغییر دهید."
            }
            icon="warehouse"
          />
        ) : (
          <div className="table-wrap">
            <table className="data-table" aria-label="فهرست انبارها">
              <thead>
                <tr>
                  <th>نام انبار</th>
                  <th>آدرس</th>
                  <th>مدیر</th>
                  <th>وضعیت</th>
                  <th>آخرین به‌روزرسانی</th>
                </tr>
              </thead>
              <tbody>
                {filteredWarehouses.map((warehouse) => (
                  <tr key={warehouse.id}>
                    <td>
                      <div className="cell-main">{warehouse.name}</div>
                      <div className="cell-sub">
                        شناسه: {formatNumber(warehouse.id)}
                      </div>
                    </td>
                    <td>{warehouse.address}</td>
                    <td>کاربر #{formatNumber(warehouse.manager)}</td>
                    <td>
                      <Badge tone={warehouse.is_active ? "success" : "neutral"} dot>
                        {warehouse.is_active ? "فعال" : "غیرفعال"}
                      </Badge>
                    </td>
                    <td>{formatDateTime(warehouse.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
