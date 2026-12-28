import { useMemo, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { DemoNotice, EmptyState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { PageHeader } from "../../components/ui/PageHeader";
import { StatCard } from "../../components/ui/StatCard";
import { useToast } from "../../components/ui/Toast";
import {
  DEMO_PARTS,
  PART_CATEGORY_LABELS,
  PART_STATUS_LABELS,
  PART_UOM_LABELS,
  type DemoPart,
} from "../../data/demo";
import { PermissionGate } from "../auth/PermissionGate";
import { PartFormModal } from "../parts/PartFormModal";
import { formatCurrency, formatNumber } from "../../lib/format";
import { partStatusTone } from "../../lib/status";
import { StockAdjustModal, TransferModal } from "./StockModals";

export const SAMPLE_PARTS = DEMO_PARTS;

export function InventoryPage() {
  const { notify } = useToast();
  const [parts, setParts] = useState<DemoPart[]>(DEMO_PARTS);
  const [search, setSearch] = useState("");
  const [location, setLocation] = useState("all");
  const [formOpen, setFormOpen] = useState(false);
  const [adjustingPart, setAdjustingPart] = useState<DemoPart | null>(null);
  const [transferOpen, setTransferOpen] = useState(false);

  const locations = useMemo(
    () => Array.from(new Set(parts.map((part) => part.location))).sort(),
    [parts],
  );

  const filteredParts = useMemo(() => {
    const query = search.trim().toLowerCase();
    return parts.filter((part) => {
      const matchesQuery =
        !query ||
        part.partNumber.toLowerCase().includes(query) ||
        part.sku.toLowerCase().includes(query) ||
        part.barcode.toLowerCase().includes(query) ||
        part.name.toLowerCase().includes(query);
      return matchesQuery && (location === "all" || part.location === location);
    });
  }, [parts, search, location]);

  const totalStock = parts.reduce((sum, part) => sum + part.stock, 0);
  const totalValue = parts.reduce((sum, part) => sum + part.stock * part.unitPrice, 0);
  const lowStock = parts.filter((part) => part.stock <= part.minStock).length;

  const handleCreate = (part: DemoPart) => {
    setParts((current) => [part, ...current]);
    setFormOpen(false);
    notify("قطعه جدید به انبار اضافه شد.");
  };

  const handleStockSave = (partId: string, stock: number) => {
    setParts((current) =>
      current.map((part) => (part.id === partId ? { ...part, stock } : part)),
    );
    setAdjustingPart(null);
    notify("موجودی قطعه به‌روزرسانی شد.");
  };

  const handleTransfer = (partId: string, destination: string) => {
    setParts((current) =>
      current.map((part) =>
        part.id === partId ? { ...part, location: destination } : part,
      ),
    );
    setTransferOpen(false);
    notify(`قطعه به ${destination} منتقل شد.`, "info");
  };

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Warehouse Operations"
        title="انبار و مدیریت قطعات هواپیما"
        subtitle="کنترل موجودی، اصلاحات انبار و جابه‌جایی قطعات بین آشیانه‌ها"
        actions={
          <PermissionGate permission="inventory:manage">
            <button
              type="button"
              className="button button-secondary"
              onClick={() => setTransferOpen(true)}
            >
              <Icon name="warehouse" size={16} />
              انتقال موجودی
            </button>
            <button
              type="button"
              className="button button-primary"
              data-testid="add-part-btn"
              onClick={() => setFormOpen(true)}
            >
              <Icon name="plus" size={16} />
              ثبت قطعه جدید در انبار
            </button>
          </PermissionGate>
        }
      />

      <DemoNotice>
        API انبار در بک‌اند هنوز فعال نشده است؛ این صفحه برای نمایش گردش کار انباردار و
        مجوزهای `inventory:view` / `inventory:manage` طراحی شده است.
      </DemoNotice>

      <section className="stats-grid">
        <StatCard label="تعداد اقلام" value={formatNumber(parts.length)} icon="warehouse" />
        <StatCard
          label="کل موجودی ثبت‌شده"
          value={formatNumber(totalStock)}
          icon="package"
          tone="info"
        />
        <StatCard label="ارزش انبار" value={formatCurrency(totalValue)} icon="wallet" tone="success" />
        <StatCard label="اقلام کم‌موجود" value={formatNumber(lowStock)} icon="alert" tone="warning" />
      </section>

      <section className="panel">
        <div className="toolbar-panel">
          <div className="field search-field">
            <label htmlFor="inventory-search">جستجو در انبار</label>
            <Icon name="search" size={16} />
            <input
              id="inventory-search"
              className="input"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="شماره قطعه، SKU، بارکد یا نام قطعه…"
            />
          </div>
          <div className="field">
            <label htmlFor="inventory-location">آشیانه</label>
            <select
              id="inventory-location"
              className="input"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
            >
              <option value="all">همه محل‌ها</option>
              {locations.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          <span className="chip">
            <Icon name="shield" size={13} />
            دسترسی انباردار
          </span>
        </div>

        {filteredParts.length === 0 ? (
          <EmptyState
            title="قلمی در انبار پیدا نشد"
            description="عبارت جستجو یا فیلتر آشیانه را تغییر دهید."
            icon="warehouse"
          />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>شماره قطعه</th>
                  <th>نام قطعه</th>
                  <th>آشیانه</th>
                  <th>دسته</th>
                  <th>موجودی</th>
                  <th>حداقل</th>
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
                      <div className="cell-sub">{part.aircraft}</div>
                      <div className="cell-sub">بارکد: {part.barcode}</div>
                    </td>
                    <td>{part.location}</td>
                    <td>{PART_CATEGORY_LABELS[part.category]}</td>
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
                    <td>
                      {formatNumber(part.minStock)} {PART_UOM_LABELS[part.primaryUom]}
                    </td>
                    <td>
                      <Badge tone={partStatusTone(part.status)}>
                        {PART_STATUS_LABELS[part.status]}
                      </Badge>
                    </td>
                    <td>
                      <PermissionGate permission="inventory:manage">
                        <button
                          type="button"
                          className="button button-secondary button-sm"
                          data-testid={`edit-part-${part.id}`}
                          onClick={() => setAdjustingPart(part)}
                        >
                          <Icon name="edit" size={14} />
                          ویرایش موجودی
                        </button>
                      </PermissionGate>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <PartFormModal
        open={formOpen}
        existingParts={parts}
        onClose={() => setFormOpen(false)}
        onSubmit={handleCreate}
      />
      <StockAdjustModal
        key={adjustingPart?.id ?? "none"}
        open={Boolean(adjustingPart)}
        part={adjustingPart}
        onClose={() => setAdjustingPart(null)}
        onSave={handleStockSave}
      />
      <TransferModal
        open={transferOpen}
        parts={parts}
        onClose={() => setTransferOpen(false)}
        onTransfer={handleTransfer}
      />
    </div>
  );
}
