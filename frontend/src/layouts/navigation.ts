import type { PermissionCode } from "@airpart/api-types";
import type { IconName } from "../components/icons";

export interface NavItem {
  path: string;
  label: string;
  description: string;
  icon: IconName;
  permission?: PermissionCode;
  anyPermissions?: PermissionCode[];
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "عملیات",
    items: [
      {
        path: "/dashboard",
        label: "داشبورد",
        description: "نمای کلی وضعیت عملیات",
        icon: "dashboard",
      },
      {
        path: "/parts",
        label: "قطعات هواپیما",
        description: "کاتالوگ و مشخصات قطعات",
        icon: "package",
        permission: "parts:read",
      },
      {
        path: "/inventory",
        label: "انبار و موجودی",
        description: "موجودی آشیانه‌ها و اصلاحات",
        icon: "warehouse",
        permission: "inventory:view",
      },
      {
        path: "/inventory/warehouses",
        label: "فهرست انبارها",
        description: "مشاهده انبارهای فعال و غیرفعال",
        icon: "warehouse",
        permission: "inventory:view",
      },
      {
        path: "/inventory/inbound-receipts",
        label: "اسناد ورود انبار",
        description: "ثبت و مشاهده سندهای ورود چندردیفی",
        icon: "receipt",
        permission: "inventory:view",
      },
    ],
  },
  {
    label: "فروش و مالی",
    items: [
      {
        path: "/sales/invoices",
        label: "فاکتورهای فروش",
        description: "ثبت و پیگیری فاکتور مشتریان",
        icon: "receipt",
        anyPermissions: ["sales:manage", "invoice:read"],
      },
      {
        path: "/finance/approvals",
        label: "تأیید مالی",
        description: "بررسی و تأیید فاکتورها",
        icon: "wallet",
        permission: "finance:approve",
      },
    ],
  },
  {
    label: "مدیریت و امنیت",
    items: [
      {
        path: "/admin/users-roles",
        label: "مدیریت نقش‌ها",
        description: "تخصیص نقش به کاربران",
        icon: "users",
        permission: "roles:assign",
      },
      {
        path: "/audit-logs",
        label: "لاگ ممیزی",
        description: "رخدادهای امنیتی و ورود کاربران",
        icon: "activity",
        permission: "audit:view",
      },
      {
        path: "/settings/security",
        label: "تنظیمات امنیتی",
        description: "رمز عبور و سیاست‌های امنیتی",
        icon: "settings",
        permission: "security:manage_settings",
      },
    ],
  },
];

export const ALL_NAV_ITEMS = NAV_GROUPS.flatMap((group) => group.items);

export function findNavItem(pathname: string): NavItem | undefined {
  if (pathname === "/" || pathname === "") return ALL_NAV_ITEMS[0];
  return ALL_NAV_ITEMS.find((item) => item.path === pathname);
}

export function canSeeNavItem(
  item: NavItem,
  hasPermission: (permission: PermissionCode) => boolean,
): boolean {
  if (item.permission) return hasPermission(item.permission);
  if (item.anyPermissions?.length) {
    return item.anyPermissions.some((permission) => hasPermission(permission));
  }
  return true;
}
