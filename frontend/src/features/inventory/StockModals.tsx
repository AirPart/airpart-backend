import { useState } from "react";
import { Icon } from "../../components/icons";
import { Modal } from "../../components/ui/Modal";
import type { DemoPart } from "../../data/demo";

export function StockAdjustModal({
  open,
  part,
  onClose,
  onSave,
}: {
  open: boolean;
  part: DemoPart | null;
  onClose: () => void;
  onSave: (partId: string, stock: number) => void;
}) {
  const [stock, setStock] = useState(part?.stock ?? 0);

  return (
    <Modal
      open={open}
      title="ویرایش موجودی"
      description={part ? `${part.partNumber} · ${part.name}` : undefined}
      onClose={onClose}
      size="sm"
      footer={
        <>
          <button type="button" className="button button-secondary" onClick={onClose}>
            انصراف
          </button>
          <button
            type="button"
            className="button button-primary"
            onClick={() => part && onSave(part.id, Math.max(0, stock))}
          >
            <Icon name="check" size={15} />
            ذخیره موجودی
          </button>
        </>
      }
    >
      <div className="field">
        <label htmlFor="stock-adjust">موجودی جدید</label>
        <input
          id="stock-adjust"
          type="number"
          min={0}
          className="input"
          value={stock}
          onChange={(event) => setStock(Number(event.target.value))}
        />
        <span className="field-hint">
          موجودی فعلی: {part?.stock ?? 0} · حداقل مجاز: {part?.minStock ?? 0}
        </span>
      </div>
    </Modal>
  );
}

export function TransferModal({
  open,
  parts,
  onClose,
  onTransfer,
}: {
  open: boolean;
  parts: DemoPart[];
  onClose: () => void;
  onTransfer: (partId: string, destination: string) => void;
}) {
  const [partId, setPartId] = useState(parts[0]?.id ?? "");
  const [destination, setDestination] = useState("");
  const selectedPart = parts.find((part) => part.id === partId);

  return (
    <Modal
      open={open}
      title="انتقال موجودی بین آشیانه‌ها"
      description="کل موجودی قطعه به محل مقصد منتقل می‌شود."
      onClose={onClose}
      footer={
        <>
          <button type="button" className="button button-secondary" onClick={onClose}>
            انصراف
          </button>
          <button
            type="button"
            className="button button-primary"
            disabled={!selectedPart || !destination.trim()}
            onClick={() => selectedPart && onTransfer(selectedPart.id, destination.trim())}
          >
            <Icon name="warehouse" size={15} />
            ثبت انتقال
          </button>
        </>
      }
    >
      <div className="form-grid">
        <div className="field span-2">
          <label htmlFor="transfer-part">قطعه</label>
          <select
            id="transfer-part"
            className="input"
            value={partId}
            onChange={(event) => setPartId(event.target.value)}
          >
            {parts.map((part) => (
              <option key={part.id} value={part.id}>
                {part.partNumber} · {part.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field span-2">
          <label htmlFor="transfer-destination">آشیانه مقصد</label>
          <input
            id="transfer-destination"
            className="input"
            value={destination}
            onChange={(event) => setDestination(event.target.value)}
            placeholder="مثال: آشیانه B-۲"
          />
        </div>
        <div className="field span-2">
          <span className="field-hint">
            محل فعلی: {selectedPart?.location ?? "نامشخص"} · تعداد: {selectedPart?.stock ?? 0} عدد
          </span>
        </div>
      </div>
    </Modal>
  );
}
