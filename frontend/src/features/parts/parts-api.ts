import type { PartDto } from "@airpart/api-types";
import { api } from "../../lib/api-client";

export interface PartListFilters {
  activeOnly?: boolean;
}

function buildListPath(filters?: PartListFilters): string {
  if (filters?.activeOnly === undefined) {
    return "/parts/";
  }

  const params = new URLSearchParams({
    active_only: String(filters.activeOnly),
  });
  return `/parts/?${params.toString()}`;
}

export function listParts(
  filters?: PartListFilters,
  signal?: AbortSignal,
): Promise<PartDto[]> {
  return api.get<PartDto[]>(buildListPath(filters), { signal });
}
