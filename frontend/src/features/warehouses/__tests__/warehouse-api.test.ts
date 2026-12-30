import { afterEach, describe, expect, it, vi } from "vitest";
import type {
  WarehouseCreateRequestDto,
  WarehouseDto,
} from "@airpart/api-types";
import { ApiError } from "../../../lib/http";
import { api } from "../../../lib/api-client";
import {
  createWarehouse,
  deactivateWarehouse,
  getWarehouse,
  listWarehouses,
  updateWarehouse,
} from "../warehouse-api";

const warehouse: WarehouseDto = {
  id: 7,
  name: "Main Warehouse",
  address: "Hangar 1",
  manager: 3,
  is_active: true,
  created_at: "2026-12-30T10:00:00Z",
  updated_at: "2026-12-30T10:00:00Z",
};

describe("warehouse API client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists warehouses and supports the active-only filter", async () => {
    const controller = new AbortController();
    const getSpy = vi.spyOn(api, "get").mockResolvedValue([warehouse]);

    await expect(
      listWarehouses({ activeOnly: true }, controller.signal),
    ).resolves.toEqual([warehouse]);
    expect(getSpy).toHaveBeenCalledWith("/warehouses/?active_only=true", {
      signal: controller.signal,
    });

    await listWarehouses({ activeOnly: false }, controller.signal);
    expect(getSpy).toHaveBeenLastCalledWith("/warehouses/?active_only=false", {
      signal: controller.signal,
    });

    await listWarehouses(undefined, controller.signal);
    expect(getSpy).toHaveBeenLastCalledWith("/warehouses/", {
      signal: controller.signal,
    });
  });

  it("reads a single warehouse", async () => {
    const controller = new AbortController();
    const getSpy = vi.spyOn(api, "get").mockResolvedValue(warehouse);

    await expect(getWarehouse(7, controller.signal)).resolves.toEqual(
      warehouse,
    );
    expect(getSpy).toHaveBeenCalledWith("/warehouses/7/", {
      signal: controller.signal,
    });
  });

  it("creates a warehouse", async () => {
    const payload: WarehouseCreateRequestDto = {
      name: "Main Warehouse",
      address: "Hangar 1",
      manager: 3,
    };
    const postSpy = vi.spyOn(api, "post").mockResolvedValue(warehouse);

    await expect(createWarehouse(payload)).resolves.toEqual(warehouse);
    expect(postSpy).toHaveBeenCalledWith("/warehouses/", payload);
  });

  it("updates a warehouse with a full PUT payload", async () => {
    const payload = {
      name: "Updated Warehouse",
      address: "Hangar 2",
      manager: 4,
    };
    const updated = { ...warehouse, ...payload };
    const putSpy = vi.spyOn(api, "put").mockResolvedValue(updated);

    await expect(updateWarehouse(7, payload)).resolves.toEqual(updated);
    expect(putSpy).toHaveBeenCalledWith("/warehouses/7/", payload);
  });

  it("deactivates a warehouse", async () => {
    const inactive = { ...warehouse, is_active: false };
    const postSpy = vi.spyOn(api, "post").mockResolvedValue(inactive);

    await expect(deactivateWarehouse(7)).resolves.toEqual(inactive);
    expect(postSpy).toHaveBeenCalledWith("/warehouses/7/deactivate/");
  });

  it("propagates API errors", async () => {
    const error = new ApiError(403, "Forbidden", { detail: "Forbidden" });
    vi.spyOn(api, "get").mockRejectedValue(error);

    await expect(listWarehouses()).rejects.toBe(error);
  });
});
