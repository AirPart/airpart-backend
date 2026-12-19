// packages/api-types/src/index.ts

export type UserRole = "admin" | "sales" | "warehouse";

export const PERMISSION_CODES = [
  "parts:read",
  "parts:create",
  "parts:update",
  "parts:delete",
  "inventory:view",
  "inventory:manage",
  "sales:manage",
  "roles:assign",
  "audit:view",
  "security:manage_settings",
] as const;

export type PermissionCode = (typeof PERMISSION_CODES)[number];

export interface UserDto {
  id: number;
  username: string;
  email: string;
  role: UserRole;
  domain: string;
  is_superuser: boolean;
  permissions: PermissionCode[];
}

export interface LoginRequestDto {
  username: string;
  password: string;
}

export interface TokenResponseDto {
  access: string;
  refresh: string;
}

export interface RefreshRequestDto {
  refresh: string;
}

export interface InvoiceListResponseDto {
  domain: string;
  invoices: Array<Record<string, unknown>>;
}
