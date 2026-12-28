import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { UNIT_OF_MEASURES } from "@airpart/api-types";
import { PartFormModal } from "../PartFormModal";
import type { DemoPart } from "../../../data/demo";

const basePart: DemoPart = {
  id: "part-001",
  partNumber: "CFM56-7B-BLADE",
  sku: "SKU-CFM56-BLADE",
  barcode: "8901000000011",
  name: "پره توربین موتور CFM56",
  category: "engine",
  stock: 12,
  minStock: 4,
  primaryUom: "pcs",
  unitPrice: 4500,
  location: "آشیانه A-۱",
  aircraft: "Boeing 737-800",
  tag: "EASA Form 1",
  status: "active",
};

function submitForm() {
  const form = screen.getByRole("dialog").querySelector("form");
  expect(form).not.toBeNull();
  fireEvent.submit(form as HTMLFormElement);
}

function fillRequiredFields(
  values: Partial<Record<"partNumber" | "name" | "sku" | "barcode", string>> = {},
) {
  fireEvent.change(screen.getByLabelText(/شماره قطعه/), {
    target: { value: values.partNumber ?? "RAD-100" },
  });
  fireEvent.change(screen.getByLabelText("نام قطعه"), {
    target: { value: values.name ?? "رادیو VHF" },
  });
  fireEvent.change(screen.getByLabelText(/SKU/), {
    target: { value: values.sku ?? "SKU-RAD-100" },
  });
  fireEvent.change(screen.getByLabelText("بارکد"), {
    target: { value: values.barcode ?? "1234567890123" },
  });
}

describe("PartFormModal", () => {
  const onClose = vi.fn();
  const onSubmit = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders SKU, barcode, and supported UoM options and submits trimmed values", () => {
    render(<PartFormModal open onClose={onClose} onSubmit={onSubmit} />);

    expect(screen.getByRole("heading", { name: "ثبت قطعه جدید" })).toBeInTheDocument();
    expect(screen.getByLabelText(/SKU/)).toBeRequired();
    expect(screen.getByLabelText("بارکد")).toBeRequired();

    const uomSelect = screen.getByLabelText("واحد اندازه‌گیری اصلی") as HTMLSelectElement;
    expect(Array.from(uomSelect.options).map((option) => option.value)).toEqual([
      ...UNIT_OF_MEASURES,
    ]);

    fillRequiredFields({
      partNumber: "  RAD-100  ",
      name: "  رادیو VHF  ",
      sku: "  SKU-RAD-100  ",
      barcode: "  1234567890123  ",
    });
    fireEvent.change(uomSelect, { target: { value: "kg" } });
    fireEvent.click(screen.getByRole("button", { name: "ثبت قطعه" }));

    expect(onSubmit).toHaveBeenCalledTimes(1);
    const submitted = onSubmit.mock.calls[0]?.[0] as DemoPart;
    expect(submitted).toMatchObject({
      partNumber: "RAD-100",
      name: "رادیو VHF",
      sku: "SKU-RAD-100",
      barcode: "1234567890123",
      primaryUom: "kg",
      category: "engine",
      status: "active",
    });
  });

  it("rejects blank required values", () => {
    render(<PartFormModal open onClose={onClose} onSubmit={onSubmit} />);

    submitForm();

    expect(onSubmit).not.toHaveBeenCalled();
    expect(
      screen.getByText("شماره قطعه، نام قطعه، SKU و بارکد الزامی است."),
    ).toBeInTheDocument();
  });

  it("rejects duplicate SKU case-insensitively and duplicate barcode", () => {
    render(
      <PartFormModal
        open
        existingParts={[basePart]}
        onClose={onClose}
        onSubmit={onSubmit}
      />,
    );

    fillRequiredFields({ sku: "sku-cfm56-blade", barcode: "NEW-BARCODE" });
    submitForm();

    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByText("SKU واردشده تکراری است.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/SKU/), {
      target: { value: "SKU-NEW" },
    });
    fireEvent.change(screen.getByLabelText("بارکد"), {
      target: { value: basePart.barcode },
    });
    submitForm();

    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByText("بارکد واردشده تکراری است.")).toBeInTheDocument();
  });

  it("allows editing the same part without conflicting with its own SKU and barcode", () => {
    render(
      <PartFormModal
        open
        initialPart={basePart}
        existingParts={[basePart]}
        onClose={onClose}
        onSubmit={onSubmit}
      />,
    );

    expect(screen.getByRole("heading", { name: "ویرایش قطعه" })).toBeInTheDocument();
    expect(screen.getByLabelText(/SKU/)).toHaveValue(basePart.sku);
    expect(screen.getByLabelText("بارکد")).toHaveValue(basePart.barcode);

    fireEvent.change(screen.getByLabelText("نام قطعه"), {
      target: { value: "پره توربین ارتقایافته" },
    });
    fireEvent.change(screen.getByLabelText("واحد اندازه‌گیری اصلی"), {
      target: { value: "meters" },
    });
    submitForm();

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        id: basePart.id,
        sku: basePart.sku,
        barcode: basePart.barcode,
        name: "پره توربین ارتقایافته",
        primaryUom: "meters",
      }),
    );
  });
});
