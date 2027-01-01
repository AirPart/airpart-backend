import { useRef, useState, type FormEvent } from "react";
import type {
  InboundReceiptCreateRequestDto,
  PartDto,
  WarehouseDto,
} from "@airpart/api-types";
import { EmptyState } from "../../components/feedback/Feedback";
import { Icon } from "../../components/icons";
import { formatCurrency } from "../../lib/format";

interface FormRow {
  key: number;
  partId: string;
  quantity: string;
  unitPrice: string;
}

interface InboundReceiptFormProps {
  warehouses: WarehouseDto[];
  parts: PartDto[];
  submitting: boolean;
  serverError: string | null;
  onSubmit: (payload: InboundReceiptCreateRequestDto) => Promise<boolean>;
}

const QUANTITY_PATTERN = /^\d+(\.\d{1,3})?$/;
const PRICE_PATTERN = /^\d+(\.\d{1,2})?$/;

function createRow(key: number): FormRow {
  return { key, partId: "", quantity: "1", unitPrice: "" };
}

function calculateLineTotal(row: FormRow): number {
  const quantity = Number(row.quantity);
  const unitPrice = Number(row.unitPrice);
  if (!Number.isFinite(quantity) || !Number.isFinite(unitPrice)) return 0;
  return quantity * unitPrice;
}

function buildPayload(
  supplier: string,
  warehouseId: string,
  referenceDocument: string,
  rows: FormRow[],
): { payload?: InboundReceiptCreateRequestDto; error?: string } {
  const trimmedSupplier = supplier.trim();
  if (!trimmedSupplier) return { error: "نام تأمین‌کننده الزامی است." };
  if (!warehouseId) return { error: "انتخاب انبار الزامی است." };
  if (rows.length === 0) return { error: "حداقل یک ردیف کالا لازم است." };

  const items = [];
  for (const [index, row] of rows.entries()) {
    const label = `ردیف ${index + 1}`;
    if (!row.partId) return { error: `${label}: انتخاب قطعه الزامی است.` };
    const quantity = row.quantity.trim();
    if (!QUANTITY_PATTERN.test(quantity) || Number(quantity) <= 0) {
      return {
        error: `${label}: تعداد باید عددی بزرگ‌تر از صفر با حداکثر سه رقم اعشار باشد.`,
      };
    }
    const unitPrice = row.unitPrice.trim();
    if (!PRICE_PATTERN.test(unitPrice)) {
      return {
        error: `${label}: قیمت واحد باید عددی صفر یا بیشتر با حداکثر دو رقم اعشار باشد.`,
      };
    }
    items.push({ part: Number(row.partId), quantity, unit_price: unitPrice });
  }
  return {
    payload: {
      supplier: trimmedSupplier,
      warehouse: Number(warehouseId),
      reference_document: referenceDocument.trim(),
      items,
    },
  };
}

export function InboundReceiptForm({
  warehouses,
  parts,
  submitting,
  serverError,
  onSubmit,
}: InboundReceiptFormProps) {
  const nextKey = useRef(2);
  const [supplier, setSupplier] = useState("");
  const [referenceDocument, setReferenceDocument] = useState("");
  const [warehouseId, setWarehouseId] = useState(() =>
    warehouses[0] ? String(warehouses[0].id) : "",
  );
  const [rows, setRows] = useState<FormRow[]>(() => [createRow(1)]);
  const [error, setError] = useState<string | null>(null);

  const total = rows.reduce((sum, row) => sum + calculateLineTotal(row), 0);

  const updateRow = (key: number, patch: Partial<FormRow>) => {
    setRows((current) =>
      current.map((row) => (row.key === key ? { ...row, ...patch } : row)),
    );
  };

  const addRow = () => {
    setError(null);
    setRows((current) => [...current, createRow(nextKey.current)]);
    nextKey.current += 1;
  };

  const removeRow = (key: number) => {
    setError(null);
    setRows((current) => current.filter((row) => row.key !== key));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const result = buildPayload(supplier, warehouseId, referenceDocument, rows);
    if (result.error || !result.payload) {
      setError(result.error ?? "اطلاعات فرم کامل نیست.");
      return;
    }
    setError(null);
    const saved = await onSubmit(result.payload);
    if (!saved) return;
    setSupplier("");
    setReferenceDocument("");
    setWarehouseId(warehouses[0] ? String(warehouses[0].id) : "");
    setRows([createRow(nextKey.current)]);
    nextKey.current += 1;
  };

  if (warehouses.length === 0 || parts.length === 0) {
    return (
      <section className="panel">
        <EmptyState
          title="اطلاعات پایه ثبت سند ورود کامل نیست"
          description="برای ثبت سند ورود، حداقل یک انبار فعال و یک قطعه فعال لازم است."
          icon="warehouse"
        />
      </section>
    );
  }

  const message = error ?? serverError;

  return (
    <section className="panel">
      <header className="panel-header">
        <div>
          <h2 className="panel-title">ثبت سند ورود جدید</h2>
          <p className="panel-subtitle">
            تأمین‌کننده و اقلام دریافتی را با تعداد و قیمت واحد ثبت کنید
          </p>
        </div>
        <Icon name="plus" size={18} />
      </header>
      <div className="panel-body">
        <form className="invoice-form" onSubmit={handleSubmit} noValidate>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="inbound-supplier">تأمین‌کننده</label>
              <input
                id="inbound-supplier"
                className="input"
                data-testid="inbound-supplier"
                value={supplier}
                onChange={(event) => setSupplier(event.target.value)}
                placeholder="مثال: Acme Air Parts"
              />
            </div>
            <div className="field">
              <label htmlFor="inbound-warehouse">انبار</label>
              <select
                id="inbound-warehouse"
                className="input"
                data-testid="inbound-warehouse"
                value={warehouseId}
                onChange={(event) => setWarehouseId(event.target.value)}
              >
                <option value="">انتخاب انبار…</option>
                {warehouses.map((warehouse) => (
                  <option key={warehouse.id} value={warehouse.id}>
                    {warehouse.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field span-2">
              <label htmlFor="inbound-reference">شماره سند مرجع</label>
              <input
                id="inbound-reference"
                className="input"
                data-testid="inbound-reference"
                value={referenceDocument}
                onChange={(event) => setReferenceDocument(event.target.value)}
                placeholder="مثال: PO-1001"
              />
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table" aria-label="ردیف‌های اقلام سند ورود">
              <thead>
                <tr>
                  <th>قطعه</th>
                  <th>تعداد</th>
                  <th>قیمت واحد</th>
                  <th>جمع ردیف</th>
                  <th>عملیات</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={row.key}>
                    <td>
                      <select
                        aria-label={`قطعه ردیف ${index + 1}`}
                        className="input"
                        data-testid={`item-part-${index}`}
                        value={row.partId}
                        onChange={(event) =>
                          updateRow(row.key, { partId: event.target.value })
                        }
                      >
                        <option value="">انتخاب قطعه…</option>
                        {parts.map((part) => (
                          <option key={part.id} value={part.id}>
                            {part.name} ({part.sku})
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <input
                        aria-label={`تعداد ردیف ${index + 1}`}
                        className="input"
                        data-testid={`item-quantity-${index}`}
                        type="number"
                        min="0.001"
                        step="0.001"
                        value={row.quantity}
                        onChange={(event) =>
                          updateRow(row.key, { quantity: event.target.value })
                        }
                      />
                    </td>
                    <td>
                      <input
                        aria-label={`قیمت واحد ردیف ${index + 1}`}
                        className="input"
                        data-testid={`item-unit-price-${index}`}
                        type="number"
                        min="0"
                        step="0.01"
                        value={row.unitPrice}
                        onChange={(event) =>
                          updateRow(row.key, { unitPrice: event.target.value })
                        }
                      />
                    </td>
                    <td data-testid={`item-line-total-${index}`}>
                      {formatCurrency(calculateLineTotal(row))}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="button button-secondary button-sm"
                        aria-label={`حذف ردیف ${index + 1}`}
                        data-testid={`remove-item-${index}`}
                        onClick={() => removeRow(row.key)}
                        disabled={rows.length === 1 || submitting}
                      >
                        <Icon name="trash" size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div>
            <button
              type="button"
              className="button button-secondary button-sm"
              data-testid="add-item-row"
              onClick={addRow}
              disabled={submitting}
            >
              <Icon name="plus" size={14} />
              افزودن ردیف
            </button>
          </div>

          <div className="invoice-summary">
            <span>جمع کل سند</span>
            <strong data-testid="receipt-total">{formatCurrency(total)}</strong>
          </div>

          {message ? (
            <p className="input-error" role="alert">
              {message}
            </p>
          ) : null}

          <button
            type="submit"
            className="button button-primary"
            data-testid="submit-inbound-receipt"
            disabled={submitting}
          >
            <Icon name="receipt" size={16} />
            {submitting ? "در حال ثبت…" : "ثبت سند ورود"}
          </button>
        </form>
      </div>
    </section>
  );
}
