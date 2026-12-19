import type { BadgeTone } from "../components/ui/Badge";
import type { InvoiceStatus, PartStatus } from "../data/demo";

export function invoiceStatusTone(status: InvoiceStatus): BadgeTone {
  switch (status) {
    case "approved":
      return "success";
    case "pending_approval":
      return "warning";
    case "rejected":
      return "danger";
    default:
      return "neutral";
  }
}

export function partStatusTone(status: PartStatus): BadgeTone {
  switch (status) {
    case "active":
      return "success";
    case "quarantine":
      return "warning";
    default:
      return "danger";
  }
}
