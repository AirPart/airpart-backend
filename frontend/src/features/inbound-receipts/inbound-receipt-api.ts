import type {
  InboundReceiptCreateRequestDto,
  InboundReceiptDto,
} from "@airpart/api-types";
import { api } from "../../lib/api-client";

export function listInboundReceipts(
  signal?: AbortSignal,
): Promise<InboundReceiptDto[]> {
  return api.get<InboundReceiptDto[]>("/inbound-receipts/", { signal });
}

export function createInboundReceipt(
  payload: InboundReceiptCreateRequestDto,
): Promise<InboundReceiptDto> {
  return api.post<InboundReceiptDto>("/inbound-receipts/", payload);
}
