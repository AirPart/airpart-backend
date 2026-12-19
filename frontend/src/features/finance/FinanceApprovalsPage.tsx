import { useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { DemoNotice, EmptyState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useToast } from "../../components/ui/Toast";
import {
  DEMO_INVOICES,
  INVOICE_STATUS_LABELS,
  type DemoInvoice,
} from "../../data/demo";
import { formatCurrency, formatDateTime, formatNumber } from "../../lib/format";
import { invoiceStatusTone } from "../../lib/status";

const initialPending = DEMO_INVOICES.filter(
  (invoice) => invoice.status === "pending_approval",
);

export function FinanceApprovalsPage() {
  const { notify } = useToast();
  const [pending, setPending] = useState<DemoInvoice[]>(initialPending);
  const [processed, setProcessed] = useState<DemoInvoice[]>(
    DEMO_INVOICES.filter((invoice) => invoice.status !== "pending_approval"),
  );

  const handleDecision = (invoice: DemoInvoice, approved: boolean) => {
    const updated: DemoInvoice = {
      ...invoice,
      status: approved ? "approved" : "rejected",
    };
    setPending((current) => current.filter((item) => item.id !== invoice.id));
    setProcessed((current) => [updated, ...current]);
    notify(
      approved ? `فاکتور ${invoice.id} تأیید شد.` : `فاکتور ${invoice.id} رد شد.`,
      approved ? "success" : "info",
    );
  };

  const pendingAmount = pending.reduce((sum, invoice) => sum + invoice.total, 0);
  const approvedCount = processed.filter(
    (invoice) => invoice.status === "approved",
  ).length;
  const approvedAmount = processed
    .filter((invoice) => invoice.status === "approved")
    .reduce((sum, invoice) => sum + invoice.total, 0);

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Finance Operations"
        title="تأیید مالی فاکتورها"
        subtitle="بررسی فاکتورهای در انتظار تأیید و ثبت تصمیم مالی"
        actions={<Badge tone="warning" dot>{formatNumber(pending.length)} فاکتور در صف</Badge>}
      />

      <DemoNotice>
        API تأیید مالی هنوز در بک‌اند وجود ندارد؛ این صفحه جریان تصمیم‌گیری نقش FINANCE را
        با مجوز `finance:approve` نمایش می‌دهد.
      </DemoNotice>

      <section className="stats-grid">
        <StatCard label="در انتظار تأیید" value={formatNumber(pending.length)} icon="alert" tone="warning" />
        <StatCard label="مبلغ در صف" value={formatCurrency(pendingAmount)} icon="wallet" tone="info" />
        <StatCard
          label="تأییدشده"
          value={formatNumber(approvedCount)}
          icon="check"
          tone="success"
        />
        <StatCard label="مبلغ تأییدشده" value={formatCurrency(approvedAmount)} icon="receipt" />
      </section>

      <section className="panel">
        <header className="panel-header">
          <div>
            <h2 className="panel-title">صف تأیید</h2>
            <p className="panel-subtitle">فاکتورهای ارسال‌شده از واحد فروش</p>
          </div>
          <Icon name="filter" size={18} />
        </header>
        {pending.length === 0 ? (
          <EmptyState
            title="صف تأیید خالی است"
            description="همه فاکتورهای ارسال‌شده بررسی شده‌اند."
            icon="check"
          />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>فاکتور</th>
                  <th>مشتری</th>
                  <th>قطعه</th>
                  <th>تعداد</th>
                  <th>مبلغ</th>
                  <th>تاریخ</th>
                  <th>عملیات</th>
                </tr>
              </thead>
              <tbody>
                {pending.map((invoice) => (
                  <tr key={invoice.id}>
                    <td><span className="part-number">{invoice.id}</span></td>
                    <td>{invoice.customer}</td>
                    <td>
                      <div className="cell-main">{invoice.partName}</div>
                      <div className="cell-sub">{invoice.partNumber}</div>
                    </td>
                    <td>{formatNumber(invoice.quantity)}</td>
                    <td>{formatCurrency(invoice.total)}</td>
                    <td>{formatDateTime(invoice.date)}</td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="button button-primary button-sm"
                          onClick={() => handleDecision(invoice, true)}
                        >
                          <Icon name="check" size={14} />
                          تأیید
                        </button>
                        <button
                          type="button"
                          className="button button-danger button-sm"
                          onClick={() => handleDecision(invoice, false)}
                        >
                          <Icon name="close" size={14} />
                          رد
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel">
        <header className="panel-header">
          <div>
            <h2 className="panel-title">تاریخچه تصمیم‌ها</h2>
            <p className="panel-subtitle">آخرین فاکتورهای بررسی‌شده</p>
          </div>
          <Icon name="activity" size={18} />
        </header>
        <div className="invoice-list">
          {processed.slice(0, 8).map((invoice) => (
            <div className="invoice-row" key={`${invoice.id}-${invoice.status}`}>
              <div className="invoice-row-main">
                <strong>{invoice.customer}</strong>
                <span>
                  {invoice.id} · {invoice.partName} · {formatDateTime(invoice.date)}
                </span>
              </div>
              <div className="invoice-row-side">
                <Badge tone={invoiceStatusTone(invoice.status)}>
                  {INVOICE_STATUS_LABELS[invoice.status]}
                </Badge>
                <span className="invoice-amount">{formatCurrency(invoice.total)}</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
