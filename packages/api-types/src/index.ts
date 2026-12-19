// packages/api-types/src/index.ts

export type UserRole = "admin" | "sales" | "warehouse" | "finance" | "hr";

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
  "invoice:read",
  "finance:approve",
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

export interface PaginatedResponseDto<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface AuthAuditLogDto {
  id: number;
  event_type: string;
  user: number | null;
  username: string | null;
  timestamp: string;
  ip_address: string | null;
  user_agent: string | null;
  metadata: Record<string, unknown>;
}

export interface RoleAssignmentRequestDto {
  role_name: string;
}

export interface RoleAssignmentResponseDto {
  message: string;
  user_id: string;
  role_name: string;
}

export type AuthzRoleName = "SUPER_ADMIN" | "SALES" | "WAREHOUSE" | "FINANCE";
