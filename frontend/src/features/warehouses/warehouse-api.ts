import type {
  WarehouseCreateRequestDto,
  WarehouseDto,
  WarehouseUpdateRequestDto,
} from "@airpart/api-types";
import { api } from "../../lib/api-client";

export interface WarehouseListFilters {
  activeOnly?: boolean;
}

function buildListPath(filters?: WarehouseListFilters): string {
  if (filters?.activeOnly === undefined) {
    return "/warehouses/";
  }

  const params = new URLSearchParams({
    active_only: String(filters.activeOnly),
  });
  return `/warehouses/?${params.toString()}`;
}

export function listWarehouses(
  filters?: WarehouseListFilters,
  signal?: AbortSignal,
): Promise<WarehouseDto[]> {
  return api.get<WarehouseDto[]>(buildListPath(filters), { signal });
}

export function getWarehouse(
  warehouseId: number,
  signal?: AbortSignal,
): Promise<WarehouseDto> {
  return api.get<WarehouseDto>(`/warehouses/${warehouseId}/`, { signal });
}

export function createWarehouse(
  payload: WarehouseCreateRequestDto,
): Promise<WarehouseDto> {
  return api.post<WarehouseDto>("/warehouses/", payload);
}

export function updateWarehouse(
  warehouseId: number,
  payload: WarehouseUpdateRequestDto,
): Promise<WarehouseDto> {
  return api.put<WarehouseDto>(`/warehouses/${warehouseId}/`, payload);
}

export function deactivateWarehouse(
  warehouseId: number,
): Promise<WarehouseDto> {
  return api.post<WarehouseDto>(`/warehouses/${warehouseId}/deactivate/`);
}
