import { useState, type FormEvent } from "react";
import { UNIT_OF_MEASURES } from "@airpart/api-types";
import { Modal } from "../../components/ui/Modal";
import {
  PART_CATEGORY_LABELS,
  PART_STATUS_LABELS,
  PART_UOM_LABELS,
  type DemoPart,
  type PartCategory,
  type PartStatus,
} from "../../data/demo";

interface PartFormModalProps {
  open: boolean;
  initialPart?: DemoPart | null;
  existingParts?: DemoPart[];
  onClose: () => void;
  onSubmit: (part: DemoPart) => void;
}

export function PartFormModal({
  open,
  initialPart,
  existingParts = [],
  onClose,
  onSubmit,
}: PartFormModalProps) {
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const partNumber = String(data.get("partNumber") ?? "").trim();
    const name = String(data.get("name") ?? "").trim();
    const sku = String(data.get("sku") ?? "").trim();
    const barcode = String(data.get("barcode") ?? "").trim();
    const primaryUomValue = String(data.get("primaryUom") ?? "pcs").trim();
    const primaryUom = UNIT_OF_MEASURES.find((value) => value === primaryUomValue);

    if (!partNumber || !name || !sku || !barcode) {
      setError("شماره قطعه، نام قطعه، SKU و بارکد الزامی است.");
      return;
    }
    if (!primaryUom) {
      setError("واحد اندازه‌گیری اصلی نامعتبر است.");
      return;
    }

    const duplicateSku = existingParts.some(
      (item) =>
        item.id !== initialPart?.id &&
        item.sku.trim().toLowerCase() === sku.toLowerCase(),
    );
    if (duplicateSku) {
      setError("SKU واردشده تکراری است.");
      return;
    }

    const duplicateBarcode = existingParts.some(
      (item) => item.id !== initialPart?.id && item.barcode.trim() === barcode,
    );
    if (duplicateBarcode) {
      setError("بارکد واردشده تکراری است.");
      return;
    }

    setError(null);
    onSubmit({
      id: initialPart?.id ?? `part-${Date.now()}`,
      partNumber,
      sku,
      barcode,
      name,
      category: String(data.get("category")) as PartCategory,
      stock: Number(data.get("stock") ?? 0),
      minStock: Number(data.get("minStock") ?? 0),
      primaryUom,
      unitPrice: Number(data.get("unitPrice") ?? 0),
      location: String(data.get("location") ?? "").trim(),
      aircraft: String(data.get("aircraft") ?? "").trim(),
      tag: String(data.get("tag") ?? "").trim(),
      status: String(data.get("status")) as PartStatus,
    });
  };

  return (
    <Modal
      open={open}
      title={initialPart ? "ویرایش قطعه" : "ثبت قطعه جدید"}
      description="اطلاعات قطعه و وضعیت airworthiness آن را وارد کنید."
      onClose={onClose}
      size="lg"
    >
      <form onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="partNumber">شماره قطعه (P/N)</label>
            <input
              id="partNumber"
              name="partNumber"
              className="input"
              defaultValue={initialPart?.partNumber}
              placeholder="مثال: CFM56-7B-BLADE"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="name">نام قطعه</label>
            <input
              id="name"
              name="name"
              className="input"
              defaultValue={initialPart?.name}
              placeholder="نام فارسی قطعه"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="sku">SKU (شناسه یکتا)</label>
            <input
              id="sku"
              name="sku"
              className="input"
              defaultValue={initialPart?.sku}
              placeholder="مثال: SKU-CFM56-BLADE"
              maxLength={64}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="barcode">بارکد</label>
            <input
              id="barcode"
              name="barcode"
              className="input"
              defaultValue={initialPart?.barcode}
              placeholder="مثال: 8901000000011"
              maxLength={64}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="primaryUom">واحد اندازه‌گیری اصلی</label>
            <select
              id="primaryUom"
              name="primaryUom"
              className="input"
              defaultValue={initialPart?.primaryUom ?? "pcs"}
            >
              {UNIT_OF_MEASURES.map((value) => (
                <option key={value} value={value}>
                  {PART_UOM_LABELS[value]} ({value})
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="category">دسته‌بندی</label>
            <select
              id="category"
              name="category"
              className="input"
              defaultValue={initialPart?.category ?? "engine"}
            >
              {Object.entries(PART_CATEGORY_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="status">وضعیت</label>
            <select
              id="status"
              name="status"
              className="input"
              defaultValue={initialPart?.status ?? "active"}
            >
              {Object.entries(PART_STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="stock">موجودی فعلی</label>
            <input
              id="stock"
              name="stock"
              type="number"
              min={0}
              className="input"
              defaultValue={initialPart?.stock ?? 0}
            />
          </div>
          <div className="field">
            <label htmlFor="minStock">حداقل موجودی</label>
            <input
              id="minStock"
              name="minStock"
              type="number"
              min={0}
              className="input"
              defaultValue={initialPart?.minStock ?? 0}
            />
          </div>
          <div className="field">
            <label htmlFor="unitPrice">قیمت واحد (دلار)</label>
            <input
              id="unitPrice"
              name="unitPrice"
              type="number"
              min={0}
              step="0.01"
              className="input"
              defaultValue={initialPart?.unitPrice ?? 0}
            />
          </div>
          <div className="field">
            <label htmlFor="location">محل نگهداری</label>
            <input
              id="location"
              name="location"
              className="input"
              defaultValue={initialPart?.location}
              placeholder="آشیانه A-۱"
            />
          </div>
          <div className="field">
            <label htmlFor="aircraft">هواپیما</label>
            <input
              id="aircraft"
              name="aircraft"
              className="input"
              defaultValue={initialPart?.aircraft}
              placeholder="Boeing 737-800"
            />
          </div>
          <div className="field">
            <label htmlFor="tag">مدرک airworthiness</label>
            <input
              id="tag"
              name="tag"
              className="input"
              defaultValue={initialPart?.tag}
              placeholder="EASA Form 1"
            />
          </div>
          {error ? <p className="input-error span-2">{error}</p> : null}
        </div>
        <div className="form-actions">
          <button type="button" className="button button-secondary" onClick={onClose}>
            انصراف
          </button>
          <button type="submit" className="button button-primary">
            {initialPart ? "ذخیره تغییرات" : "ثبت قطعه"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
