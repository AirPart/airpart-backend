import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type {
  InboundReceiptDto,
  PartDto,
  PermissionCode,
  WarehouseDto,
} from "@airpart/api-types";
import { ToastProvider } from "../../../components/ui/Toast";
import { ApiError } from "../../../lib/http";
import { formatCurrency } from "../../../lib/format";
import { usePermission } from "../../auth/usePermission";
import { listParts } from "../../parts/parts-api";
import { listWarehouses } from "../../warehouses/warehouse-api";
import { InboundReceiptsPage } from "../InboundReceiptsPage";
import { createInboundReceipt, listInboundReceipts } from "../inbound-receipt-api";

vi.mock("../inbound-receipt-api", () => ({
  listInboundReceipts: vi.fn(),
  createInboundReceipt: vi.fn(),
}));
vi.mock("../../parts/parts-api", () => ({ listParts: vi.fn() }));
vi.mock("../../warehouses/warehouse-api", () => ({ listWarehouses: vi.fn() }));
vi.mock("../../auth/usePermission", () => ({ usePermission: vi.fn() }));

const warehouse: WarehouseDto = {
  id: 1,
  name: "انبار مرکزی",
  address: "آشیانه ۱",
  manager: 7,
  is_active: true,
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-02T10:00:00Z",
};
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
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-01T10:00:00Z",
};
const receipt: InboundReceiptDto = {
  id: 4,
  supplier: "Acme Air Parts",
  warehouse: 1,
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

const mockUsePermission = vi.mocked(usePermission);
const mockListReceipts = vi.mocked(listInboundReceipts);
const mockCreateReceipt = vi.mocked(createInboundReceipt);
const mockListParts = vi.mocked(listParts);
const mockListWarehouses = vi.mocked(listWarehouses);

function grant(permissions: PermissionCode[]) {
  mockUsePermission.mockReturnValue({
    hasPermission: (code) => permissions.includes(code),
    hasAnyPermission: (codes) => codes.some((code) => permissions.includes(code)),
  });
}

function renderPage() {
  return render(
    <ToastProvider>
      <InboundReceiptsPage />
    </ToastProvider>,
  );
}

describe("InboundReceiptsPage", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    grant(["inventory:view", "inventory:manage"]);
    mockListReceipts.mockResolvedValue([]);
    mockListWarehouses.mockResolvedValue([warehouse]);
    mockListParts.mockResolvedValue([part]);
    mockCreateReceipt.mockResolvedValue(receipt);
  });

  it("shows forbidden access and does not fetch without inventory:view", () => {
    grant([]);
    renderPage();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "شما مجوز مشاهده اسناد ورود را ندارید.",
    );
    expect(mockListReceipts).not.toHaveBeenCalled();
  });

  it("renders item rows and line/document totals for viewers", async () => {
    grant(["inventory:view"]);
    mockListReceipts.mockResolvedValue([receipt]);
    renderPage();

    const region = await screen.findByRole("region", { name: "سند ورود 4" });
    expect(within(region).getByText("Brake Pad")).toBeInTheDocument();
    expect(screen.getByTestId("receipt-total-4").textContent).toBe(
      formatCurrency(25.63),
    );
    expect(screen.getByTestId("item-line-total-4-9").textContent).toBe(
      formatCurrency(25.63),
    );
    expect(screen.getByText("دسترسی ثبت سند ورود ندارید")).toBeInTheDocument();
    expect(mockListWarehouses).not.toHaveBeenCalled();
    expect(mockListParts).not.toHaveBeenCalled();
  });

  it("loads active base data and submits a multi-item receipt", async () => {
    renderPage();
    expect(await screen.findByText("ثبت سند ورود جدید")).toBeInTheDocument();
    expect(mockListWarehouses).toHaveBeenCalledWith(
      { activeOnly: true },
      expect.any(AbortSignal),
    );
    expect(mockListParts).toHaveBeenCalledWith(
      { activeOnly: true },
      expect.any(AbortSignal),
    );

    fireEvent.change(screen.getByLabelText("تأمین‌کننده"), {
      target: { value: "Acme Air Parts" },
    });
    fireEvent.change(screen.getByLabelText("قطعه ردیف 1"), {
      target: { value: "3" },
    });
    fireEvent.change(screen.getByLabelText("تعداد ردیف 1"), {
      target: { value: "2.5" },
    });
    fireEvent.change(screen.getByLabelText("قیمت واحد ردیف 1"), {
      target: { value: "10.25" },
    });
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    await waitFor(() =>
      expect(mockCreateReceipt).toHaveBeenCalledWith({
        supplier: "Acme Air Parts",
        warehouse: 1,
        reference_document: "",
        items: [{ part: 3, quantity: "2.5", unit_price: "10.25" }],
      }),
    );
    expect(
      await screen.findByRole("region", { name: "سند ورود 4" }),
    ).toBeInTheDocument();
  });

  it("shows API errors and retries loading", async () => {
    mockListReceipts
      .mockRejectedValueOnce(new ApiError(500, "خطای سرور", { detail: "خطای سرور" }))
      .mockResolvedValueOnce([]);
    renderPage();
    expect(await screen.findByRole("alert")).toHaveTextContent("خطای سرور");
    fireEvent.click(screen.getByRole("button", { name: /تلاش دوباره/ }));
    await waitFor(() => expect(mockListReceipts).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("هنوز سند ورودی ثبت نشده است")).toBeInTheDocument();
  });
});
