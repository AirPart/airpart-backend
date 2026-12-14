import React, { useState } from "react";
import { SAMPLE_PARTS } from "../inventory/InventoryPage";

export function SalesInvoicePage() {
  const [selectedPartId, setSelectedPartId] = useState(SAMPLE_PARTS[0]?.id);
  const [quantity, setQuantity] = useState(1);
  const [customerName, setCustomerName] = useState("");
  const [invoices, setInvoices] = useState<Array<{ id: string; customer: string; total: number }>>([]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const part = SAMPLE_PARTS.find((p) => p.id === selectedPartId);
    if (!part) return;

    const total = part.unitPrice * quantity;
    setInvoices((prev) => [
      ...prev,
      {
        id: `INV-${Date.now().toString().slice(-4)}`,
        customer: customerName,
        total,
      },
    ]);
    setCustomerName("");
  };

  return (
    <div style={{ padding: "1.5rem" }}>
      <h2>میز فروش و صدور فاکتور قطعات</h2>
      
      <form onSubmit={handleSubmit} style={{ background: "#f8fafc", padding: "1rem", borderRadius: "8px", maxWidth: "500px" }}>
        <div>
          <label>نام شرکت هواپیمایی / مشتری:</label>
          <input
            required
            data-testid="customer-name-input"
            value={customerName}
            onChange={(e) => setCustomerName(e.target.value)}
            style={{ width: "100%", margin: "0.5rem 0" }}
          />
        </div>

        <div>
          <label>انتخاب قطعه:</label>
          <select
            value={selectedPartId}
            onChange={(e) => setSelectedPartId(e.target.value)}
            style={{ width: "100%", margin: "0.5rem 0" }}
          >
            {SAMPLE_PARTS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.partNumber} - {p.name} (${p.unitPrice})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label>تعداد:</label>
          <input
            type="number"
            min={1}
            value={quantity}
            onChange={(e) => setQuantity(Number(e.target.value))}
            style={{ width: "100%", margin: "0.5rem 0" }}
          />
        </div>

        <button
          type="submit"
          data-testid="submit-invoice-btn"
          style={{ backgroundColor: "#16a34a", color: "white", padding: "0.5rem 1rem", border: "none", borderRadius: "4px" }}
        >
          ثبت و صدور نهایی فاکتور
        </button>
      </form>

      <div style={{ marginTop: "2rem" }}>
        <h3>فاکتورهای صادر شده اخیر</h3>
        <ul>
          {invoices.map((inv) => (
            <li key={inv.id}>
              {inv.id} | مشتری: {inv.customer} | مبلغ کل: ${inv.total.toLocaleString()}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}