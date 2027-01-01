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

export const UNIT_OF_MEASURES = ["pcs", "kg", "meters"] as const;

export type UnitOfMeasure = (typeof UNIT_OF_MEASURES)[number];

export interface UnitOfMeasureOptionDto {
  value: UnitOfMeasure;
  label: string;
}

export interface PartDto {
  id: number;
  name: string;
  sku: string;
  barcode: string;
  primary_uom: UnitOfMeasure;
  primary_uom_display: string;
  category: number | null;
  category_name: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PartCreateRequestDto {
  name: string;
  sku: string;
  barcode: string;
  primary_uom?: UnitOfMeasure;
  category?: number | null;
}

export type PartUpdateRequestDto = Partial<PartCreateRequestDto>;

export interface WarehouseDto {
  id: number;
  name: string;
  address: string;
  manager: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface WarehouseCreateRequestDto {
  name: string;
  address: string;
  manager: number;
}

export type WarehouseUpdateRequestDto = WarehouseCreateRequestDto;

export type InboundReceiptStatus = "draft" | "finalized";

export interface InboundReceiptItemDto {
  id: number;
  part: number;
  part_name: string;
  part_sku: string;
  quantity: string;
  unit_price: string;
  line_total: string;
}

export interface InboundReceiptDto {
  id: number;
  supplier: string;
  warehouse: number;
  reference_document: string;
  date: string;
  status: InboundReceiptStatus;
  items: InboundReceiptItemDto[];
  total: string;
  created_at: string;
  updated_at: string;
}

export interface InboundReceiptItemCreateRequestDto {
  part: number;
  quantity: string;
  unit_price: string;
}

export interface InboundReceiptCreateRequestDto {
  supplier: string;
  warehouse: number;
  reference_document?: string;
  date?: string;
  items: InboundReceiptItemCreateRequestDto[];
}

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
