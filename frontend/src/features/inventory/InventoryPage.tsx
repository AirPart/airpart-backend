import { PermissionGate } from "../auth/PermissionGate";

export interface AirplanePart {
  id: string;
  partNumber: string;
  name: string;
  category: "Engine" | "Hydraulics" | "Avionics" | "Fuselage";
  stock: number;
  unitPrice: number;
}

export const SAMPLE_PARTS: AirplanePart[] = [
  {
    id: "part-001",
    partNumber: "CFM56-7B-BLADE",
    name: "پره توربین موتور CFM56",
    category: "Engine",
    stock: 12,
    unitPrice: 4500,
  },
  {
    id: "part-002",
    partNumber: "B737-HYD-ACTUATOR",
    name: "اکچویتور هیدرولیک بال بوئینگ ۷۳۷",
    category: "Hydraulics",
    stock: 4,
    unitPrice: 8200,
  },
  {
    id: "part-003",
    partNumber: "A320-AVN-ALTIMETER",
    name: "ارتفاع‌سنج دیجیتال ایرباس ۳۲۰",
    category: "Avionics",
    stock: 2,
    unitPrice: 12500,
  },
];

export function InventoryPage() {
  return (
    <div style={{ padding: "1.5rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>انبار و مدیریت قطعات هواپیما</h2>
        
        {/* این دکمه فقط برای کارمندان انبار نمایش داده می‌شود */}
        <PermissionGate permission="inventory:manage">
          <button
            data-testid="add-part-btn"
            style={{ backgroundColor: "#0284c7", color: "white", padding: "0.5rem 1rem", border: "none", borderRadius: "4px" }}
          >
            + ثبت قطعه جدید در انبار
          </button>
        </PermissionGate>
      </div>

      <table style={{ width: "100%", marginTop: "1rem", borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ background: "#f1f5f9", textAlign: "right" }}>
            <th style={{ padding: "8px" }}>پارت نامبر (P/N)</th>
            <th style={{ padding: "8px" }}>نام قطعه</th>
            <th style={{ padding: "8px" }}>دسته‌بندی</th>
            <th style={{ padding: "8px" }}>موجودی آشیانه</th>
            <th style={{ padding: "8px" }}>قیمت واحد ($)</th>
            <th style={{ padding: "8px" }}>عملیات</th>
          </tr>
        </thead>
        <tbody>
          {SAMPLE_PARTS.map((part) => (
            <tr key={part.id} style={{ borderBottom: "1px solid #e2e8f0" }}>
              <td style={{ padding: "8px" }}>{part.partNumber}</td>
              <td style={{ padding: "8px" }}>{part.name}</td>
              <td style={{ padding: "8px" }}>{part.category}</td>
              <td style={{ padding: "8px" }}>{part.stock} عدد</td>
              <td style={{ padding: "8px" }}>${part.unitPrice.toLocaleString()}</td>
              <td style={{ padding: "8px" }}>
                {/* دکمه‌های ویرایش و حذف فقط مخصوص انباردار هستند */}
                <PermissionGate permission="inventory:manage" fallback={<span>فقط مشاهده</span>}>
                  <button data-testid={`edit-part-${part.id}`}>ویرایش موجودی</button>
                </PermissionGate>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}