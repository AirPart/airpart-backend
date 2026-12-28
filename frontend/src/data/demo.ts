import type { UnitOfMeasure } from "@airpart/api-types";

export type PartCategory = "engine" | "hydraulics" | "avionics" | "airframe";
export type PartStatus = "active" | "quarantine" | "scrapped";

export interface DemoPart {
  id: string;
  partNumber: string;
  sku: string;
  barcode: string;
  name: string;
  category: PartCategory;
  stock: number;
  minStock: number;
  primaryUom: UnitOfMeasure;
  unitPrice: number;
  location: string;
  aircraft: string;
  tag: string;
  status: PartStatus;
}

export const PART_UOM_LABELS: Record<UnitOfMeasure, string> = {
  pcs: "عدد",
  kg: "کیلوگرم",
  meters: "متر",
};

export const PART_CATEGORY_LABELS: Record<PartCategory, string> = {
  engine: "موتور",
  hydraulics: "هیدرولیک",
  avionics: "آویونیک",
  airframe: "سازه و بدنه",
};

export const PART_STATUS_LABELS: Record<PartStatus, string> = {
  active: "فعال",
  quarantine: "قرنطینه",
  scrapped: "اسقاط",
};

export const DEMO_PARTS: DemoPart[] = [
  {
    id: "part-001",
    partNumber: "CFM56-7B-BLADE",
    sku: "SKU-CFM56-BLADE",
    barcode: "8901000000011",
    name: "پره توربین موتور CFM56",
    category: "engine",
    stock: 12,
    minStock: 4,
    primaryUom: "pcs",
    unitPrice: 4500,
    location: "آشیانه A-۱",
    aircraft: "Boeing 737-800",
    tag: "EASA Form 1",
    status: "active",
  },
  {
    id: "part-002",
    partNumber: "B737-HYD-ACTUATOR",
    sku: "SKU-B737-ACTUATOR",
    barcode: "8901000000028",
    name: "اکچویتور هیدرولیک بال بوئینگ ۷۳۷",
    category: "hydraulics",
    stock: 4,
    minStock: 6,
    primaryUom: "pcs",
    unitPrice: 8200,
    location: "آشیانه A-۲",
    aircraft: "Boeing 737-800",
    tag: "FAA 8130-3",
    status: "active",
  },
  {
    id: "part-003",
    partNumber: "A320-AVN-ALTIMETER",
    sku: "SKU-A320-ALTIMETER",
    barcode: "8901000000035",
    name: "ارتفاع‌سنج دیجیتال ایرباس ۳۲۰",
    category: "avionics",
    stock: 2,
    minStock: 3,
    primaryUom: "pcs",
    unitPrice: 12500,
    location: "انبار آویونیک",
    aircraft: "Airbus A320",
    tag: "EASA Form 1",
    status: "active",
  },
  {
    id: "part-004",
    partNumber: "A330-LDG-SEAL",
    sku: "SKU-A330-SEAL",
    barcode: "8901000000042",
    name: "کیت سیل چرخ دماغه ایرباس ۳۳۰",
    category: "hydraulics",
    stock: 28,
    minStock: 10,
    primaryUom: "meters",
    unitPrice: 640,
    location: "آشیانه B-۱",
    aircraft: "Airbus A330",
    tag: "FAA 8130-3",
    status: "active",
  },
  {
    id: "part-005",
    partNumber: "B787-ELEC-PSU",
    sku: "SKU-B787-PSU",
    barcode: "8901000000059",
    name: "واحد تغذیه برق مسافر بوئینگ ۷۸۷",
    category: "avionics",
    stock: 7,
    minStock: 4,
    primaryUom: "pcs",
    unitPrice: 3100,
    location: "انبار آویونیک",
    aircraft: "Boeing 787",
    tag: "EASA Form 1",
    status: "active",
  },
  {
    id: "part-006",
    partNumber: "ATR72-PROP-BLADE",
    sku: "SKU-ATR72-BLADE",
    barcode: "8901000000066",
    name: "پره پروانه ATR 72",
    category: "engine",
    stock: 1,
    minStock: 2,
    primaryUom: "pcs",
    unitPrice: 9800,
    location: "آشیانه C-۱",
    aircraft: "ATR 72-600",
    tag: "EASA Form 1",
    status: "quarantine",
  },
  {
    id: "part-007",
    partNumber: "B737-FUSE-PANEL",
    sku: "SKU-B737-PANEL",
    barcode: "8901000000073",
    name: "پنل دسترسی بدنه بوئینگ ۷۳۷",
    category: "airframe",
    stock: 16,
    minStock: 5,
    primaryUom: "pcs",
    unitPrice: 1750,
    location: "آشیانه A-۱",
    aircraft: "Boeing 737-800",
    tag: "FAA 8130-3",
    status: "active",
  },
  {
    id: "part-008",
    partNumber: "A320-BRK-ASSY",
    sku: "SKU-A320-BRAKE",
    barcode: "8901000000080",
    name: "مجموعه ترمز اصلی ایرباس ۳۲۰",
    category: "hydraulics",
    stock: 3,
    minStock: 4,
    primaryUom: "pcs",
    unitPrice: 11400,
    location: "آشیانه B-۲",
    aircraft: "Airbus A320",
    tag: "EASA Form 1",
    status: "active",
  },
];

export type InvoiceStatus = "draft" | "pending_approval" | "approved" | "rejected";

export interface DemoInvoice {
  id: string;
  customer: string;
  partNumber: string;
  partName: string;
  quantity: number;
  total: number;
  status: InvoiceStatus;
  date: string;
  createdBy: string;
}

export const INVOICE_STATUS_LABELS: Record<InvoiceStatus, string> = {
  draft: "پیش‌نویس",
  pending_approval: "در انتظار تأیید",
  approved: "تأیید شده",
  rejected: "رد شده",
};

export const DEMO_INVOICES: DemoInvoice[] = [
  {
    id: "INV-1405-021",
    customer: "هواپیمایی ماهان",
    partNumber: "CFM56-7B-BLADE",
    partName: "پره توربین موتور CFM56",
    quantity: 2,
    total: 9000,
    status: "pending_approval",
    date: "2026-12-18T09:20:00Z",
    createdBy: "alice",
  },
  {
    id: "INV-1405-020",
    customer: "هواپیمایی ایران‌ایر",
    partNumber: "A320-AVN-ALTIMETER",
    partName: "ارتفاع‌سنج دیجیتال ایرباس ۳۲۰",
    quantity: 1,
    total: 12500,
    status: "approved",
    date: "2026-12-17T14:05:00Z",
    createdBy: "alice",
  },
  {
    id: "INV-1405-019",
    customer: "هواپیمایی آسمان",
    partNumber: "B737-HYD-ACTUATOR",
    partName: "اکچویتور هیدرولیک بال بوئینگ ۷۳۷",
    quantity: 1,
    total: 8200,
    status: "pending_approval",
    date: "2026-12-16T11:45:00Z",
    createdBy: "bob",
  },
  {
    id: "INV-1405-018",
    customer: "هواپیمایی کاسپین",
    partNumber: "A330-LDG-SEAL",
    partName: "کیت سیل چرخ دماغه ایرباس ۳۳۰",
    quantity: 4,
    total: 2560,
    status: "rejected",
    date: "2026-12-15T08:30:00Z",
    createdBy: "bob",
  },
  {
    id: "INV-1405-017",
    customer: "هواپیمایی وارش",
    partNumber: "B787-ELEC-PSU",
    partName: "واحد تغذیه برق مسافر بوئینگ ۷۸۷",
    quantity: 3,
    total: 9300,
    status: "approved",
    date: "2026-12-14T16:10:00Z",
    createdBy: "alice",
  },
];
