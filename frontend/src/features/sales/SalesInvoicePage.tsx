import { useMemo, useState, type FormEvent } from "react";
import { Badge } from "../../components/ui/Badge";
import { DemoNotice, EmptyState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useToast } from "../../components/ui/Toast";
import {
  DEMO_INVOICES,
  DEMO_PARTS,
  INVOICE_STATUS_LABELS,
  type DemoInvoice,
  type InvoiceStatus,
} from "../../data/demo";
import { useAuth } from "../auth/AuthContext";
import { usePermission } from "../auth/usePermission";
import { formatCurrency, formatDateTime, formatNumber } from "../../lib/format";
import { invoiceStatusTone } from "../../lib/status";

type StatusFilter = InvoiceStatus | "all";

export function SalesInvoicePage() {
  const { user } = useAuth();
  const { hasPermission } = usePermission();
  const { notify } = useToast();
  const [invoices, setInvoices] = useState<DemoInvoice[]>(DEMO_INVOICES);
  const [customerName, setCustomerName] = useState("");
  const [selectedPartId, setSelectedPartId] = useState(DEMO_PARTS[0]?.id ?? "");
  const [quantity, setQuantity] = useState(1);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [error, setError] = useState<string | null>(null);

  const selectedPart = DEMO_PARTS.find((part) => part.id === selectedPartId);
  const total = (selectedPart?.unitPrice ?? 0) * quantity;
  const canManage = hasPermission("sales:manage");

  const filteredInvoices = useMemo(
    () =>
      invoices.filter(
        (invoice) => statusFilter === "all" || invoice.status === statusFilter,
      ),
    [invoices, statusFilter],
  );

  const pendingCount = invoices.filter(
    (invoice) => invoice.status === "pending_approval",
  ).length;
  const approvedTotal = invoices
    .filter((invoice) => invoice.status === "approved")
    .reduce((sum, invoice) => sum + invoice.total, 0);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!customerName.trim()) {
      setError("نام مشتری الزامی است.");
      return;
    }
    if (!selectedPart) {
      setError("یک قطعه انتخاب کنید.");
      return;
    }
    if (quantity < 1) {
      setError("تعداد باید حداقل ۱ باشد.");
      return;
    }

    setError(null);
    const newInvoice: DemoInvoice = {
      id: `INV-${Date.now().toString().slice(-6)}`,
      customer: customerName.trim(),
      partNumber: selectedPart.partNumber,
      partName: selectedPart.name,
      quantity,
      total,
      status: "pending_approval",
      date: new Date().toISOString(),
      createdBy: user?.username ?? "unknown",
    };

    setInvoices((current) => [newInvoice, ...current]);
    setCustomerName("");
    setQuantity(1);
    notify("فاکتور ثبت شد و برای تأیید مالی ارسال شد.");
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Sales Operations"
        title="میز فروش و صدور فاکتور"
        subtitle={`مدیریت سفارش مشتریان در دامنه ${user?.domain ?? "نامشخص"}`}
        actions={
          <Badge tone={pendingCount > 0 ? "warning" : "success"} dot>
            {pendingCount > 0 ? `${formatNumber(pendingCount)} فاکتور در انتظار تأیید` : "همه فاکتورها بررسی شده‌اند"}
          </Badge>
        }
      />

      <DemoNotice>
        API صدور فاکتور در بک‌اند فعلاً فقط یک GET نمونه دارد؛ فرم و جریان تأیید برای نمایش
        کامل قابلیت `sales:manage` با داده‌ی محلی کار می‌کند.
      </DemoNotice>

      <section className="stats-grid">
        <StatCard label="کل فاکتورها" value={formatNumber(invoices.length)} icon="receipt" />
        <StatCard
          label="در انتظار تأیید"
          value={formatNumber(pendingCount)}
          icon="alert"
          tone="warning"
        />
        <StatCard
          label="فروش تأییدشده"
          value={formatCurrency(approvedTotal)}
          icon="wallet"
          tone="success"
        />
        <StatCard
          label="مشتریان فعال"
          value={formatNumber(new Set(invoices.map((invoice) => invoice.customer)).size)}
          icon="users"
          tone="info"
        />
      </section>

      <div className="invoice-layout">
        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">ثبت فاکتور جدید</h2>
              <p className="panel-subtitle">قطعه، تعداد و مشتری را مشخص کنید</p>
            </div>
            <Icon name="plus" size={18} />
          </header>
          <div className="panel-body">
            {canManage ? (
              <form className="invoice-form" onSubmit={handleSubmit}>
                <div className="field">
                  <label htmlFor="customer-name">نام شرکت هواپیمایی / مشتری</label>
                  <input
                    id="customer-name"
                    className="input"
                    data-testid="customer-name-input"
                    value={customerName}
                    onChange={(event) => setCustomerName(event.target.value)}
                    placeholder="مثال: هواپیمایی ماهان"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="invoice-part">قطعه</label>
                  <select
                    id="invoice-part"
                    className="input"
                    value={selectedPartId}
                    onChange={(event) => setSelectedPartId(event.target.value)}
                  >
                    {DEMO_PARTS.map((part) => (
                      <option key={part.id} value={part.id}>
                        {part.partNumber} · {part.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="invoice-quantity">تعداد</label>
                    <input
                      id="invoice-quantity"
                      type="number"
                      min={1}
                      className="input"
                      value={quantity}
                      onChange={(event) => setQuantity(Number(event.target.value))}
                    />
                  </div>
                  <div className="field">
                    <label>قیمت واحد</label>
                    <div className="input" aria-readonly="true">
                      {formatCurrency(selectedPart?.unitPrice ?? 0)}
                    </div>
                  </div>
                </div>
                <div className="invoice-summary">
                  <span>جمع کل فاکتور</span>
                  <strong>{formatCurrency(total)}</strong>
                </div>
                {error ? <p className="input-error">{error}</p> : null}
                <button type="submit" className="button button-primary" data-testid="submit-invoice-btn">
                  <Icon name="receipt" size={16} />
                  ثبت و صدور نهایی فاکتور
                </button>
              </form>
            ) : (
              <EmptyState
                title="دسترسی ثبت فاکتور ندارید"
                description="برای صدور فاکتور به مجوز sales:manage نیاز است."
                icon="lock"
              />
            )}
          </div>
        </section>

        <section className="panel">
          <header className="panel-header">
            <div>
              <h2 className="panel-title">فاکتورهای اخیر</h2>
              <p className="panel-subtitle">آخرین سفارش‌های ثبت‌شده در دامنه</p>
            </div>
            <select
              className="input"
              aria-label="فیلتر وضعیت فاکتور"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
              style={{ maxWidth: 150 }}
            >
              <option value="all">همه وضعیت‌ها</option>
              {Object.entries(INVOICE_STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </header>
          {filteredInvoices.length === 0 ? (
            <EmptyState
              title="فاکتوری با این وضعیت وجود ندارد"
              description="فیلتر وضعیت را تغییر دهید یا فاکتور جدیدی ثبت کنید."
              icon="receipt"
            />
          ) : (
            <div className="invoice-list">
              {filteredInvoices.map((invoice) => (
                <div className="invoice-row" key={invoice.id}>
                  <div className="invoice-row-main">
                    <strong>{invoice.customer}</strong>
                    <span>
                      {invoice.id} · {invoice.partName} · {formatNumber(invoice.quantity)} عدد
                    </span>
                    <span>{formatDateTime(invoice.date)}</span>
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
          )}
        </section>
      </div>
    </div>
  );
}
