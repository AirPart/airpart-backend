import { useMemo, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { DemoNotice, EmptyState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { Modal } from "../../components/ui/Modal";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useToast } from "../../components/ui/Toast";
import {
  DEMO_PARTS,
  PART_CATEGORY_LABELS,
  PART_STATUS_LABELS,
  PART_UOM_LABELS,
  type DemoPart,
  type PartCategory,
  type PartStatus,
} from "../../data/demo";
import { PermissionGate } from "../auth/PermissionGate";
import { usePermission } from "../auth/usePermission";
import { formatCurrency, formatNumber } from "../../lib/format";
import { partStatusTone } from "../../lib/status";
import { PartFormModal } from "./PartFormModal";

type CategoryFilter = PartCategory | "all";
type StatusFilter = PartStatus | "all";

export function PartsPage() {
  const { notify } = useToast();
  const { hasPermission } = usePermission();
  const [parts, setParts] = useState<DemoPart[]>(DEMO_PARTS);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [formOpen, setFormOpen] = useState(false);
  const [editingPart, setEditingPart] = useState<DemoPart | null>(null);
  const [deletingPart, setDeletingPart] = useState<DemoPart | null>(null);

  const filteredParts = useMemo(() => {
    const query = search.trim().toLowerCase();
    return parts.filter((part) => {
      const matchesQuery =
        !query ||
        part.partNumber.toLowerCase().includes(query) ||
        part.sku.toLowerCase().includes(query) ||
        part.barcode.toLowerCase().includes(query) ||
        part.name.toLowerCase().includes(query) ||
        part.aircraft.toLowerCase().includes(query);
      const matchesCategory = category === "all" || part.category === category;
      const matchesStatus = status === "all" || part.status === status;
      return matchesQuery && matchesCategory && matchesStatus;
    });
  }, [parts, search, category, status]);

  const totalValue = parts.reduce((sum, part) => sum + part.stock * part.unitPrice, 0);
  const lowStock = parts.filter((part) => part.stock <= part.minStock).length;

  const openCreate = () => {
    setEditingPart(null);
    setFormOpen(true);
  };

  const openEdit = (part: DemoPart) => {
    setEditingPart(part);
    setFormOpen(true);
  };

  const handleSubmit = (part: DemoPart) => {
    setParts((current) => {
      const exists = current.some((item) => item.id === part.id);
      return exists
        ? current.map((item) => (item.id === part.id ? part : item))
        : [part, ...current];
    });
    setFormOpen(false);
    notify(editingPart ? "قطعه با موفقیت ویرایش شد." : "قطعه جدید ثبت شد.");
  };

  const handleDelete = () => {
    if (!deletingPart) return;
    setParts((current) => current.filter((part) => part.id !== deletingPart.id));
    notify(`قطعه ${deletingPart.partNumber} حذف شد.`, "info");
    setDeletingPart(null);
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Aircraft Parts"
        title="کاتالوگ قطعات هواپیما"
        subtitle="مدیریت قطعات، مدارک airworthiness و وضعیت موجودی در آشیانه‌ها"
        actions={
          <PermissionGate permission="parts:create">
            <button type="button" className="button button-primary" onClick={openCreate}>
              <Icon name="plus" size={16} />
              ثبت قطعه جدید
            </button>
          </PermissionGate>
        }
      />

      <DemoNotice>
        API کاتالوگ قطعات پیاده‌سازی شده است؛ این صفحه فعلاً برای نمایش تجربه کاربری و مجوزها
        با داده‌ی نمونه کار می‌کند و اتصال کامل به API در گام بعدی انجام می‌شود.
      </DemoNotice>

      <section className="stats-grid">
        <StatCard label="کل قطعات" value={formatNumber(parts.length)} icon="package" />
        <StatCard
          label="ارزش کاتالوگ"
          value={formatCurrency(totalValue)}
          icon="wallet"
          tone="info"
        />
        <StatCard
          label="موجودی کم"
          value={formatNumber(lowStock)}
          icon="alert"
          tone="warning"
        />
        <StatCard
          label="قطعات قرنطینه"
          value={formatNumber(parts.filter((part) => part.status === "quarantine").length)}
          icon="shield"
          tone="success"
        />
      </section>

      <section className="panel">
        <div className="toolbar-panel">
          <div className="field search-field">
            <label htmlFor="parts-search">جستجو</label>
            <Icon name="search" size={16} />
            <input
              id="parts-search"
              className="input"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="شماره قطعه، SKU، بارکد، نام یا هواپیما…"
            />
          </div>
          <div className="field">
            <label htmlFor="parts-category">دسته‌بندی</label>
            <select
              id="parts-category"
              className="input"
              value={category}
              onChange={(event) => setCategory(event.target.value as CategoryFilter)}
            >
              <option value="all">همه دسته‌ها</option>
              {Object.entries(PART_CATEGORY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="parts-status">وضعیت</label>
            <select
              id="parts-status"
              className="input"
              value={status}
              onChange={(event) => setStatus(event.target.value as StatusFilter)}
            >
              <option value="all">همه وضعیت‌ها</option>
              {Object.entries(PART_STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            className="button button-ghost button-sm"
            onClick={() => {
              setSearch("");
              setCategory("all");
              setStatus("all");
            }}
          >
            پاک‌کردن فیلترها
          </button>
        </div>

        {filteredParts.length === 0 ? (
          <EmptyState
            title="قطعه‌ای پیدا نشد"
            description="فیلترها را تغییر دهید یا قطعه جدیدی ثبت کنید."
            icon="search"
          />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>شماره قطعه</th>
                  <th>نام قطعه</th>
                  <th>دسته</th>
                  <th>هواپیما</th>
                  <th>موجودی</th>
                  <th>قیمت واحد</th>
                  <th>وضعیت</th>
                  <th>عملیات</th>
                </tr>
              </thead>
              <tbody>
                {filteredParts.map((part) => (
                  <tr key={part.id}>
                    <td>
                      <span className="part-number">{part.partNumber}</span>
                      <div className="cell-sub">SKU: {part.sku}</div>
                    </td>
                    <td>
                      <div className="cell-main">{part.name}</div>
                      <div className="cell-sub">{part.tag}</div>
                      <div className="cell-sub">بارکد: {part.barcode}</div>
                    </td>
                    <td>{PART_CATEGORY_LABELS[part.category]}</td>
                    <td>{part.aircraft}</td>
                    <td>
                      <div className="stock-cell">
                        <span>
                          {formatNumber(part.stock)} {PART_UOM_LABELS[part.primaryUom]}
                        </span>
                        <span
                          className={`stock-bar${
                            part.stock === 0 ? " empty" : part.stock <= part.minStock ? " low" : ""
                          }`}
                        >
                          <span
                            style={{
                              width: `${Math.min(100, (part.stock / Math.max(part.minStock * 3, 1)) * 100)}%`,
                            }}
                          />
                        </span>
                      </div>
                    </td>
                    <td>{formatCurrency(part.unitPrice)}</td>
                    <td>
                      <Badge tone={partStatusTone(part.status)}>
                        {PART_STATUS_LABELS[part.status]}
                      </Badge>
                    </td>
                    <td>
                      <div className="table-actions">
                        {hasPermission("parts:update") ? (
                          <button
                            type="button"
                            className="button button-ghost button-sm"
                            onClick={() => openEdit(part)}
                          >
                            <Icon name="edit" size={14} />
                            ویرایش
                          </button>
                        ) : null}
                        {hasPermission("parts:delete") ? (
                          <button
                            type="button"
                            className="button button-ghost button-sm"
                            onClick={() => setDeletingPart(part)}
                          >
                            <Icon name="trash" size={14} />
                            حذف
                          </button>
                        ) : null}
                        {!hasPermission("parts:update") && !hasPermission("parts:delete") ? (
                          <span className="cell-sub">فقط مشاهده</span>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <PartFormModal
        key={editingPart?.id ?? "new"}
        open={formOpen}
        initialPart={editingPart}
        existingParts={parts}
        onClose={() => setFormOpen(false)}
        onSubmit={handleSubmit}
      />

      <Modal
        open={Boolean(deletingPart)}
        title="حذف قطعه"
        description="این عملیات قطعه را از کاتالوگ حذف می‌کند."
        onClose={() => setDeletingPart(null)}
        size="sm"
        footer={
          <>
            <button
              type="button"
              className="button button-secondary"
              onClick={() => setDeletingPart(null)}
            >
              انصراف
            </button>
            <button type="button" className="button button-danger" onClick={handleDelete}>
              <Icon name="trash" size={15} />
              حذف قطعه
            </button>
          </>
        }
      >
        <p>
          آیا از حذف قطعه <strong>{deletingPart?.partNumber}</strong> مطمئن هستید؟ این عملیات
          قابل بازگشت نیست.
        </p>
      </Modal>
    </div>
  );
}
