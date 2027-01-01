import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { PartDto, WarehouseDto } from "@airpart/api-types";
import { formatCurrency } from "../../../lib/format";
import { InboundReceiptForm } from "../InboundReceiptForm";

const warehouse: WarehouseDto = {
  id: 1,
  name: "انبار مرکزی",
  address: "آشیانه ۱",
  manager: 7,
  is_active: true,
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-02T10:00:00Z",
};

const basePart: PartDto = {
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

const parts: PartDto[] = [
  basePart,
  { ...basePart, id: 4, name: "Oil Filter", sku: "OF-02", barcode: "OF-0002" },
];

function change(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function renderForm(onSubmit = vi.fn().mockResolvedValue(true)) {
  render(
    <InboundReceiptForm
      warehouses={[warehouse]}
      parts={parts}
      submitting={false}
      serverError={null}
      onSubmit={onSubmit}
    />,
  );
  return onSubmit;
}

describe("InboundReceiptForm", () => {
  it("adds/removes rows and calculates live line/document totals", async () => {
    const onSubmit = renderForm();
    change("تأمین‌کننده", "  Acme Air Parts  ");
    change("شماره سند مرجع", "  PO-1001  ");
    change("قطعه ردیف 1", "3");
    change("تعداد ردیف 1", "2");
    change("قیمت واحد ردیف 1", "10.5");
    expect(screen.getByTestId("item-line-total-0").textContent).toBe(
      formatCurrency(21),
    );
    expect(screen.getByTestId("receipt-total").textContent).toBe(
      formatCurrency(21),
    );

    fireEvent.click(screen.getByTestId("add-item-row"));
    expect(screen.getByLabelText("قطعه ردیف 2")).toBeInTheDocument();
    change("قطعه ردیف 2", "4");
    change("قیمت واحد ردیف 2", "3");
    expect(screen.getByTestId("item-line-total-1").textContent).toBe(
      formatCurrency(3),
    );
    expect(screen.getByTestId("receipt-total").textContent).toBe(
      formatCurrency(24),
    );

    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith({
        supplier: "Acme Air Parts",
        warehouse: 1,
        reference_document: "PO-1001",
        items: [
          { part: 3, quantity: "2", unit_price: "10.5" },
          { part: 4, quantity: "1", unit_price: "3" },
        ],
      }),
    );
    expect(screen.getByLabelText("تأمین‌کننده")).toHaveValue("");
    expect(screen.queryByLabelText("قطعه ردیف 2")).not.toBeInTheDocument();

    fireEvent.click(screen.getByTestId("add-item-row"));
    fireEvent.click(screen.getByTestId("remove-item-1"));
    expect(screen.queryByLabelText("قطعه ردیف 2")).not.toBeInTheDocument();
  });

  it("validates required fields, quantities, and unit prices", async () => {
    const onSubmit = renderForm();
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "نام تأمین‌کننده الزامی است.",
    );
    expect(onSubmit).not.toHaveBeenCalled();

    change("تأمین‌کننده", "Acme");
    change("قطعه ردیف 1", "3");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(screen.getByRole("alert")).toHaveTextContent("قیمت واحد");

    change("قیمت واحد ردیف 1", "-1");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(screen.getByRole("alert")).toHaveTextContent(
      "قیمت واحد باید عددی صفر یا بیشتر",
    );

    change("قیمت واحد ردیف 1", "1.234");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(screen.getByRole("alert")).toHaveTextContent("حداکثر دو رقم اعشار");

    change("قیمت واحد ردیف 1", "10");
    change("تعداد ردیف 1", "0");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(screen.getByRole("alert")).toHaveTextContent(
      "تعداد باید عددی بزرگ‌تر از صفر",
    );

    change("تعداد ردیف 1", "1.2345");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    expect(screen.getByRole("alert")).toHaveTextContent("حداکثر سه رقم اعشار");

    change("تعداد ردیف 1", "1");
    change("قیمت واحد ردیف 1", "0");
    fireEvent.click(screen.getByTestId("submit-inbound-receipt"));
    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith({
        supplier: "Acme",
        warehouse: 1,
        reference_document: "",
        items: [{ part: 3, quantity: "1", unit_price: "0" }],
      }),
    );
  });

  it("shows a prerequisite message when active base data is missing", () => {
    render(
      <InboundReceiptForm
        warehouses={[]}
        parts={parts}
        submitting={false}
        serverError={null}
        onSubmit={vi.fn()}
      />,
    );
    expect(
      screen.getByText("اطلاعات پایه ثبت سند ورود کامل نیست"),
    ).toBeInTheDocument();
  });
});
