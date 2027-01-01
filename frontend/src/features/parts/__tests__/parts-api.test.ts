import { afterEach, describe, expect, it, vi } from "vitest";
import type { PartDto } from "@airpart/api-types";
import { api } from "../../../lib/api-client";
import { listParts } from "../parts-api";

const part: PartDto = {
  id: 3,
  name: "Brake Pad",
  sku: "BP-01",
  barcode: "BP-0001",
  primary_uom: "pcs",
  primary_uom_display: "Piece",
  category: null,
  category_name: null,
  is_active: true,
  created_at: "2026-12-30T10:00:00Z",
  updated_at: "2026-12-30T10:00:00Z",
};

describe("parts API client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists parts and supports the active-only filter", async () => {
    const controller = new AbortController();
    const getSpy = vi.spyOn(api, "get").mockResolvedValue([part]);

    await expect(listParts({ activeOnly: true }, controller.signal)).resolves.toEqual([
      part,
    ]);
    expect(getSpy).toHaveBeenCalledWith("/parts/?active_only=true", {
      signal: controller.signal,
    });

    await listParts({ activeOnly: false }, controller.signal);
    expect(getSpy).toHaveBeenLastCalledWith("/parts/?active_only=false", {
      signal: controller.signal,
    });

    await listParts(undefined, controller.signal);
    expect(getSpy).toHaveBeenLastCalledWith("/parts/", {
      signal: controller.signal,
    });
  });
});
