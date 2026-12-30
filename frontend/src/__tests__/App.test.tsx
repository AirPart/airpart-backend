import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { App } from "../App";
import * as AuthContextModule from "../features/auth/AuthContext";
import * as RouterModule from "../lib/router";
import type { UserDto } from "@airpart/api-types";

vi.mock("../features/auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../lib/router", () => ({
  usePathname: vi.fn(),
  navigate: vi.fn(),
}));

vi.mock("../features/warehouses/warehouse-api", () => ({
  listWarehouses: vi.fn().mockResolvedValue([]),
}));

describe("App Root Guard Routing", () => {
  const mockUser: UserDto = {
    id: 1,
    username: "pilot_tech",
    email: "tech@airpart.internal",
    role: "admin",
    domain: "tehran-branch",
    permissions: ["security:manage_settings"],
    is_superuser: false,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading state when auth status is loading", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "loading",
      user: null,
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/");

    render(<App />);

    expect(screen.getByRole("status")).toHaveTextContent("در حال بارگذاری…");
  });

  it("renders LoginPage when auth status is anonymous", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "anonymous",
      user: null,
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/");

    render(<App />);

    // LoginPage renders username and password inputs
    expect(screen.getByLabelText(/نام کاربری/i)).toBeInTheDocument();
    expect(RouterModule.navigate).toHaveBeenCalledWith("/login");
  });

  it("renders SecuritySettingsPage when user has required permission", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "authenticated",
      user: mockUser,
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/settings/security");

    render(<App />);

    // SecuritySettingsPage renders change password section
    expect(
      screen.getByRole("heading", { name: /تغییر رمز عبور/i }),
    ).toBeInTheDocument();
  });

  it("renders WarehousesPage when user has inventory:view", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "authenticated",
      user: {
        ...mockUser,
        permissions: ["inventory:view"],
      },
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/inventory/warehouses");

    render(<App />);

    expect(
      screen.getByRole("heading", { name: "فهرست انبارها" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "فهرست انبارها" }),
    ).toBeInTheDocument();
  });

  it("redirects away from WarehousesPage when user lacks inventory:view", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "authenticated",
      user: {
        ...mockUser,
        permissions: [],
      },
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/inventory/warehouses");

    render(<App />);

    expect(RouterModule.navigate).toHaveBeenCalledWith("/");
    expect(
      screen.queryByRole("heading", { name: "فهرست انبارها" }),
    ).not.toBeInTheDocument();
  });

  it("redirects and does not render SecuritySettingsPage when user lacks permission", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "authenticated",
      user: {
        ...mockUser,
        permissions: [],
      },
      login: vi.fn(),
      logout: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/settings/security");

    render(<App />);

    expect(RouterModule.navigate).toHaveBeenCalledWith("/");
    expect(
      screen.queryByRole("heading", { name: /تغییر رمز عبور/i }),
    ).toBeNull();
  });
});