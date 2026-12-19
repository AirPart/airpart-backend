import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { PermissionGate } from "../PermissionGate";
import * as usePermissionModule from "../usePermission";

vi.mock("../usePermission");

describe("PermissionGate Component", () => {
  const mockUsePermission = vi.mocked(usePermissionModule.usePermission);

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders children when single permission is granted", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: (perm: string) => perm === "parts:create",
      hasAnyPermission: vi.fn(),
    });

    render(
      <PermissionGate permission="parts:create">
        <button type="button">ثبت قطعه هواپیما</button>
      </PermissionGate>
    );

    expect(screen.getByRole("button", { name: "ثبت قطعه هواپیما" })).toBeInTheDocument();
  });

  it("renders fallback and hides children when single permission is denied", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: () => false,
      hasAnyPermission: vi.fn(),
    });

    render(
      <PermissionGate
        permission="parts:delete"
        fallback={<span>شما مجوز حذف قطعه را ندارید</span>}
      >
        <button type="button">حذف قطعه</button>
      </PermissionGate>
    );

    expect(screen.queryByRole("button", { name: "حذف قطعه" })).not.toBeInTheDocument();
    expect(screen.getByText("شما مجوز حذف قطعه را ندارید")).toBeInTheDocument();
  });

  it("renders children when any permission is granted (requireAll = false)", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: vi.fn(),
      hasAnyPermission: (perms: string[]) => perms.includes("parts:read"),
    });

    render(
      <PermissionGate permissions={["parts:read", "inventory:view"]} requireAll={false}>
        <div>مشاهده لیست قطعات</div>
      </PermissionGate>
    );

    expect(screen.getByText("مشاهده لیست قطعات")).toBeInTheDocument();
  });

  it("renders fallback when requireAll is true and user lacks some permissions", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: (perm: string) => perm === "inventory:manage",
      hasAnyPermission: vi.fn(),
    });

    render(
      <PermissionGate
        permissions={["inventory:manage", "inventory:view"]}
        requireAll={true}
        fallback={<span>نیازمند مجوز بازرسی و ترخیص آشیانه</span>}
      >
        <button type="button">ترخیص قطعه</button>
      </PermissionGate>
    );

    expect(screen.queryByRole("button", { name: "ترخیص قطعه" })).not.toBeInTheDocument();
    expect(screen.getByText("نیازمند مجوز بازرسی و ترخیص آشیانه")).toBeInTheDocument();
  });

  it("renders children when requireAll is true and user has all permissions", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: (perm: string) =>
        ["inventory:manage", "inventory:view"].includes(perm),
      hasAnyPermission: vi.fn(),
    });

    render(
      <PermissionGate
        permissions={["inventory:manage", "inventory:view"]}
        requireAll={true}
      >
        <button type="button">ترخیص کامل قطعه</button>
      </PermissionGate>
    );

    expect(screen.getByRole("button", { name: "ترخیص کامل قطعه" })).toBeInTheDocument();
  });

  it("renders children by default when no permission requirements are passed", () => {
    mockUsePermission.mockReturnValue({
      hasPermission: vi.fn(),
      hasAnyPermission: vi.fn(),
    });

    render(
      <PermissionGate>
        <div>محتوای عمومی قطعه</div>
      </PermissionGate>
    );

    expect(screen.getByText("محتوای عمومی قطعه")).toBeInTheDocument();
  });
});