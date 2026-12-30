import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { WarehouseDto } from "@airpart/api-types";
import { ApiError } from "../../../lib/http";
import { usePermission } from "../../auth/usePermission";
import { listWarehouses } from "../warehouse-api";
import { WarehousesPage } from "../WarehousesPage";

vi.mock("../warehouse-api", () => ({
  listWarehouses: vi.fn(),
}));

vi.mock("../../auth/usePermission", () => ({
  usePermission: vi.fn(),
}));

const activeWarehouse: WarehouseDto = {
  id: 1,
  name: "انبار مرکزی",
  address: "آشیانه ۱",
  manager: 7,
  is_active: true,
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-02T10:00:00Z",
};

const inactiveWarehouse: WarehouseDto = {
  id: 2,
  name: "انبار قدیمی",
  address: "آشیانه ۲",
  manager: 8,
  is_active: false,
  created_at: "2026-01-03T10:00:00Z",
  updated_at: "2026-01-04T10:00:00Z",
};

const mockListWarehouses = vi.mocked(listWarehouses);
const mockUsePermission = vi.mocked(usePermission);

function grantViewPermission(allowed = true) {
  mockUsePermission.mockReturnValue({
    hasPermission: () => allowed,
    hasAnyPermission: () => allowed,
  });
}

describe("WarehousesPage", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    grantViewPermission();
  });

  it("shows forbidden access and does not fetch without inventory:view", () => {
    grantViewPermission(false);

    render(<WarehousesPage />);

    expect(screen.getByRole("alert")).toHaveTextContent(
      "شما مجوز مشاهده انبارها را ندارید.",
    );
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    expect(mockListWarehouses).not.toHaveBeenCalled();
  });

  it("shows a loading state while fetching warehouses", () => {
    mockListWarehouses.mockReturnValue(new Promise<WarehouseDto[]>(() => {}));

    render(<WarehousesPage />);

    expect(screen.getByRole("status")).toHaveTextContent("در حال دریافت اطلاعات…");
    expect(mockListWarehouses).toHaveBeenCalledWith(undefined, expect.any(AbortSignal));
  });

  it("renders active and inactive warehouses and filters by search and status", async () => {
    mockListWarehouses.mockResolvedValue([activeWarehouse, inactiveWarehouse]);

    render(<WarehousesPage />);

    expect(await screen.findByText("انبار مرکزی")).toBeInTheDocument();
    expect(screen.getByText("انبار قدیمی")).toBeInTheDocument();

    const table = screen.getByRole("table", { name: "فهرست انبارها" });
    const activeRow = within(table).getByText("انبار مرکزی").closest("tr");
    const inactiveRow = within(table).getByText("انبار قدیمی").closest("tr");
    expect(within(activeRow as HTMLTableRowElement).getByText("فعال")).toBeInTheDocument();
    expect(
      within(inactiveRow as HTMLTableRowElement).getByText("غیرفعال"),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("جستجوی انبار"), {
      target: { value: "قدیمی" },
    });
    expect(screen.queryByText("انبار مرکزی")).not.toBeInTheDocument();
    expect(screen.getByText("انبار قدیمی")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("جستجوی انبار"), {
      target: { value: "" },
    });
    fireEvent.change(screen.getByLabelText("وضعیت"), {
      target: { value: "inactive" },
    });
    expect(screen.queryByText("انبار مرکزی")).not.toBeInTheDocument();
    expect(screen.getByText("انبار قدیمی")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("وضعیت"), {
      target: { value: "active" },
    });
    expect(screen.getByText("انبار مرکزی")).toBeInTheDocument();
    expect(screen.queryByText("انبار قدیمی")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("جستجوی انبار"), {
      target: { value: "وجود ندارد" },
    });
    expect(screen.getByText("انباری با این فیلترها پیدا نشد")).toBeInTheDocument();
  });

  it("shows an empty state when no warehouses are registered", async () => {
    mockListWarehouses.mockResolvedValue([]);

    render(<WarehousesPage />);

    expect(await screen.findByText("انباری ثبت نشده است")).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });

  it("shows forbidden error when the API returns 403", async () => {
    mockListWarehouses.mockRejectedValue(
      new ApiError(403, "Forbidden", { detail: "Forbidden" }),
    );

    render(<WarehousesPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "شما مجوز مشاهده انبارها را ندارید.",
    );
  });

  it("shows API errors and retries on request", async () => {
    mockListWarehouses
      .mockRejectedValueOnce(new ApiError(500, "خطای سرور", { detail: "خطای سرور" }))
      .mockResolvedValueOnce([activeWarehouse]);

    render(<WarehousesPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent("خطای سرور");

    fireEvent.click(screen.getByRole("button", { name: /تلاش دوباره/ }));

    expect(await screen.findByText("انبار مرکزی")).toBeInTheDocument();
    await waitFor(() => expect(mockListWarehouses).toHaveBeenCalledTimes(2));
  });
});
