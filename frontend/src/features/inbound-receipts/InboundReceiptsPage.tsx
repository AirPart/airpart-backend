import { useEffect, useState } from "react";
import type {
  InboundReceiptCreateRequestDto,
  InboundReceiptDto,
  PartDto,
  WarehouseDto,
} from "@airpart/api-types";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { Badge } from "../../components/ui/Badge";
import { PageHeader } from "../../components/ui/PageHeader";
import { useToast } from "../../components/ui/Toast";
import { formatCurrency, formatNumber } from "../../lib/format";
import { ApiError } from "../../lib/http";
import { usePermission } from "../auth/usePermission";
import { listParts } from "../parts/parts-api";
import { listWarehouses } from "../warehouses/warehouse-api";
import { InboundReceiptForm } from "./InboundReceiptForm";
import {
  createInboundReceipt,
  listInboundReceipts,
} from "./inbound-receipt-api";

const FORBIDDEN_MESSAGE = "شما مجوز مشاهده اسناد ورود را ندارید.";
const STATUS_LABELS: Record<InboundReceiptDto["status"], string> = {
  draft: "پیش‌نویس",
  finalized: "نهایی‌شده",
};

export function InboundReceiptsPage() {
  const { hasPermission } = usePermission();
  const { notify } = useToast();
  const canView = hasPermission("inventory:view");
  const canManage = hasPermission("inventory:manage");
  const [receipts, setReceipts] = useState<InboundReceiptDto[]>([]);
  const [warehouses, setWarehouses] = useState<WarehouseDto[]>([]);
  const [parts, setParts] = useState<PartDto[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (!canView) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    Promise.all([
      listInboundReceipts(controller.signal),
      canManage
        ? listWarehouses({ activeOnly: true }, controller.signal)
        : Promise.resolve([]),
      canManage
        ? listParts({ activeOnly: true }, controller.signal)
        : Promise.resolve([]),
    ])
      .then(([receiptList, warehouseList, partList]) => {
        if (controller.signal.aborted) return;
        setReceipts(receiptList);
        setWarehouses(warehouseList);
        setParts(partList);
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
  }, [canView, canManage, reloadKey]);

  const handleCreate = async (payload: InboundReceiptCreateRequestDto) => {
    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await createInboundReceipt(payload);
      setReceipts((current) => [created, ...current]);
      notify("سند ورود انبار با موفقیت ثبت شد.");
      return true;
    } catch (caught) {
      setSubmitError(
        caught instanceof ApiError
          ? caught.message
          : "ثبت سند ورود انجام نشد. دوباره تلاش کنید.",
      );
      return false;
    } finally {
      setSubmitting(false);
    }
  };

  const header = (
    <PageHeader
      eyebrow="Inbound Receiving"
      title="اسناد ورود انبار"
      subtitle="ثبت سندهای ورود چندردیفی و مشاهده تعداد، قیمت واحد و جمع کل"
      actions={
        canView ? (
          <>
            <Badge tone="success" dot>
              اتصال مستقیم به API
            </Badge>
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
      {loading ? (
        <section className="panel">
          <LoadingState />
        </section>
      ) : error ? (
        <section className="panel">
          <ErrorState
            description={error}
            onRetry={() => setReloadKey((value) => value + 1)}
          />
        </section>
      ) : (
        <>
          {canManage ? (
            <InboundReceiptForm
              warehouses={warehouses}
              parts={parts}
              submitting={submitting}
              serverError={submitError}
              onSubmit={handleCreate}
            />
          ) : (
            <section className="panel">
              <EmptyState
                title="دسترسی ثبت سند ورود ندارید"
                description="برای ثبت سند ورود به مجوز inventory:manage نیاز دارید."
                icon="lock"
              />
            </section>
          )}

          <section className="panel">
            <header className="panel-header">
              <div>
                <h2 className="panel-title">اسناد ورود ثبت‌شده</h2>
                <p className="panel-subtitle">
                  مشاهده اقلام، تعداد، قیمت واحد و جمع کل هر سند
                </p>
              </div>
              <Icon name="receipt" size={18} />
            </header>
            {receipts.length === 0 ? (
              <EmptyState
                title="هنوز سند ورودی ثبت نشده است"
                description="نخستین سند ورود را با اقلام و جمع کل آن ثبت کنید."
                icon="receipt"
              />
            ) : (
              receipts.map((receipt) => (
                <section
                  key={receipt.id}
                  aria-label={`سند ورود ${receipt.id}`}
                  style={{ borderTop: "1px solid var(--border)" }}
                >
                  <header className="panel-header">
                    <div>
                      <h3 className="panel-title">
                        سند ورود #{formatNumber(receipt.id)} · {receipt.supplier}
                      </h3>
                      <p className="panel-subtitle">
                        انبار #{formatNumber(receipt.warehouse)} · تاریخ {receipt.date}
                        {receipt.reference_document
                          ? ` · مرجع ${receipt.reference_document}`
                          : ""}
                      </p>
                    </div>
                    <div className="invoice-row-side">
                      <Badge tone={receipt.status === "finalized" ? "success" : "warning"}>
                        {STATUS_LABELS[receipt.status]}
                      </Badge>
                      <span
                        className="invoice-amount"
                        data-testid={`receipt-total-${receipt.id}`}
                      >
                        {formatCurrency(Number(receipt.total))}
                      </span>
                    </div>
                  </header>
                  <div className="table-wrap">
                    <table
                      className="data-table"
                      aria-label={`اقلام سند ورود ${receipt.id}`}
                    >
                      <thead>
                        <tr>
                          <th>قطعه</th>
                          <th>تعداد</th>
                          <th>قیمت واحد</th>
                          <th>جمع ردیف</th>
                        </tr>
                      </thead>
                      <tbody>
                        {receipt.items.map((item) => (
                          <tr key={item.id}>
                            <td>
                              <div className="cell-main">{item.part_name}</div>
                              <div className="cell-sub">SKU: {item.part_sku}</div>
                            </td>
                            <td>{formatNumber(Number(item.quantity))}</td>
                            <td>{formatCurrency(Number(item.unit_price))}</td>
                            <td data-testid={`item-line-total-${receipt.id}-${item.id}`}>
                              {formatCurrency(Number(item.line_total))}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              ))
            )}
          </section>
        </>
      )}
    </div>
  );
}
