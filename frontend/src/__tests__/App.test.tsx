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

describe("App Root Guard Routing", () => {
  const mockUser: UserDto = {
    id: 1,
    username: "pilot_tech",
    email: "tech@airpart.internal",
    role: "staff",
    permissions: ["security.manage_settings"],
    is_active: true,
    is_staff: true,
    is_superuser: false,
    date_joined: new Date().toISOString(),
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
      refreshUser: vi.fn(),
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
      refreshUser: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/");

    render(<App />);

    // LoginPage renders username and password inputs
    expect(screen.getByLabelText(/نام کاربری/i)).toBeInTheDocument();
  });

  it("renders SecuritySettingsPage when user has required permission", () => {
    vi.mocked(AuthContextModule.useAuth).mockReturnValue({
      status: "authenticated",
      user: mockUser,
      login: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/settings/security");

    render(<App />);

    // SecuritySettingsPage renders change password section
    expect(
      screen.getByRole("heading", { name: /تغییر رمز عبور/i }),
    ).toBeInTheDocument();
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
      refreshUser: vi.fn(),
    });
    vi.mocked(RouterModule.usePathname).mockReturnValue("/settings/security");

    render(<App />);

    expect(RouterModule.navigate).toHaveBeenCalledWith("/");
    expect(
      screen.queryByRole("heading", { name: /تغییر رمز عبور/i }),
    ).toBeNull();
  });
});