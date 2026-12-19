import type { AuthzRoleName, PermissionCode } from "@airpart/api-types";

export interface RoleDefinition {
  name: AuthzRoleName;
  title: string;
  description: string;
  permissions: PermissionCode[];
  tone: "primary" | "success" | "warning" | "info";
}

export const ROLE_CATALOG: RoleDefinition[] = [
  {
    name: "SUPER_ADMIN",
    title: "مدیر ارشد سامانه",
    description: "دسترسی کامل به تمام ماژول‌ها، تنظیمات امنیتی و مدیریت نقش‌ها",
    permissions: [
      "parts:read",
      "parts:create",
      "parts:update",
      "parts:delete",
      "inventory:view",
      "inventory:manage",
      "sales:manage",
      "invoice:read",
      "finance:approve",
      "roles:assign",
      "audit:view",
      "security:manage_settings",
    ],
    tone: "primary",
  },
  {
    name: "SALES",
    title: "کارشناس فروش",
    description: "ثبت و پیگیری فاکتورها و مشاهده موجودی قطعات",
    permissions: ["parts:read", "inventory:view", "sales:manage", "invoice:read"],
    tone: "info",
  },
  {
    name: "WAREHOUSE",
    title: "انباردار",
    description: "مدیریت قطعات، اصلاح موجودی و جابه‌جایی بین آشیانه‌ها",
    permissions: ["parts:read", "parts:create", "parts:update", "inventory:view", "inventory:manage"],
    tone: "success",
  },
  {
    name: "FINANCE",
    title: "کارشناس مالی",
    description: "بررسی و تأیید فاکتورهای فروش و مشاهده اطلاعات قطعات",
    permissions: ["parts:read", "finance:approve"],
    tone: "warning",
  },
];

export const ROLE_TITLES: Record<string, string> = {
  SUPER_ADMIN: "مدیر ارشد سامانه",
  SALES: "کارشناس فروش",
  WAREHOUSE: "انباردار",
  FINANCE: "کارشناس مالی",
  admin: "مدیر سامانه",
  sales: "کارشناس فروش",
  warehouse: "انباردار",
  finance: "کارشناس مالی",
  hr: "منابع انسانی",
};

export function roleTitle(role: string | undefined): string {
  if (!role) return "کاربر سامانه";
  return ROLE_TITLES[role] ?? role;
}

export const PERMISSION_LABELS: Record<PermissionCode, string> = {
  "parts:read": "مشاهده قطعات",
  "parts:create": "ایجاد قطعه",
  "parts:update": "ویرایش قطعه",
  "parts:delete": "حذف قطعه",
  "inventory:view": "مشاهده موجودی",
  "inventory:manage": "مدیریت موجودی",
  "sales:manage": "مدیریت فروش",
  "invoice:read": "مشاهده فاکتور",
  "finance:approve": "تأیید مالی",
  "roles:assign": "تخصیص نقش",
  "audit:view": "مشاهده لاگ ممیزی",
  "security:manage_settings": "مدیریت تنظیمات امنیتی",
};
