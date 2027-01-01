import { afterEach, describe, expect, it, vi } from "vitest";
import type {
  InboundReceiptCreateRequestDto,
  InboundReceiptDto,
} from "@airpart/api-types";
import { api } from "../../../lib/api-client";
import { ApiError } from "../../../lib/http";
import {
  createInboundReceipt,
  listInboundReceipts,
} from "../inbound-receipt-api";

const receipt: InboundReceiptDto = {
  id: 4,
  supplier: "Acme Air Parts",
  warehouse: 2,
  reference_document: "PO-1001",
  date: "2026-12-31",
  status: "draft",
  items: [
    {
      id: 9,
      part: 3,
      part_name: "Brake Pad",
      part_sku: "BP-01",
      quantity: "2.500",
      unit_price: "10.25",
      line_total: "25.63",
    },
  ],
  total: "25.63",
  created_at: "2026-12-31T10:00:00Z",
  updated_at: "2026-12-31T10:00:00Z",
};

describe("inbound receipt API client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists inbound receipts and forwards the abort signal", async () => {
    const controller = new AbortController();
    const getSpy = vi.spyOn(api, "get").mockResolvedValue([receipt]);

    await expect(listInboundReceipts(controller.signal)).resolves.toEqual([
      receipt,
    ]);
    expect(getSpy).toHaveBeenCalledWith("/inbound-receipts/", {
      signal: controller.signal,
    });
  });

  it("creates an inbound receipt with item rows", async () => {
    const payload: InboundReceiptCreateRequestDto = {
      supplier: "Acme Air Parts",
      warehouse: 2,
      reference_document: "PO-1001",
      items: [{ part: 3, quantity: "2.500", unit_price: "10.25" }],
    };
    const postSpy = vi.spyOn(api, "post").mockResolvedValue(receipt);

    await expect(createInboundReceipt(payload)).resolves.toEqual(receipt);
    expect(postSpy).toHaveBeenCalledWith("/inbound-receipts/", payload);
  });

  it("propagates API errors", async () => {
    const error = new ApiError(400, "At least one item is required.", {
      items: ["At least one item is required."],
    });
    vi.spyOn(api, "post").mockRejectedValue(error);

    await expect(
      createInboundReceipt({ supplier: "Acme", warehouse: 2, items: [] }),
    ).rejects.toBe(error);
  });
});
