import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProtectedRoute } from "../ProtectedRoute";
import * as AuthContextModule from "../AuthContext";
import * as UsePermissionModule from "../usePermission";
import * as RouterModule from "../../../lib/router";
import type { UserDto } from "@airpart/api-types";

vi.mock("../AuthContext");
vi.mock("../usePermission");
vi.mock("../../../lib/router");

const mockNavigate = vi.fn();

function createMockUser(permissions: UserDto["permissions"]): UserDto {
  return {
    id: 1,
    username: "pilot_tech",
    email: "pilot@airpart.aero",
    role: "admin",
    domain: "aviation",
    is_superuser: false,
    permissions,
  };
}

describe("ProtectedRoute Component", () => {
  const mockHasPermission = vi.fn();
  const mockHasAnyPermission = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();

    vi.spyOn(RouterModule, "navigate").mockImplementation(mockNavigate);

    vi.spyOn(UsePermissionModule, "usePermission").mockReturnValue({
      hasPermission: mockHasPermission,
      hasAnyPermission: mockHasAnyPermission,
    });
  });

  it("renders loading state when authentication status is loading", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "loading",
      user: null,
      login: vi.fn(),
      logout: vi.fn(),
    });

    render(
      <ProtectedRoute permission="parts:read">
        <div>Protected Aircraft Parts</div>
      </ProtectedRoute>,
    );

    expect(screen.getByRole("status")).toHaveTextContent("در حال بارگذاری…");
    expect(screen.queryByText("Protected Aircraft Parts")).toBeNull();
  });

  it("navigates to unauthenticated path when user is anonymous", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "anonymous",
      user: null,
      login: vi.fn(),
      logout: vi.fn(),
    });

    render(
      <ProtectedRoute
        permission="parts:read"
        unauthenticatedRedirectTo="/login"
      >
        <div>Protected Aircraft Parts</div>
      </ProtectedRoute>,
    );

    expect(mockNavigate).toHaveBeenCalledWith("/login");
    expect(screen.queryByText("Protected Aircraft Parts")).toBeNull();
  });

  it("renders fallback message when user lacks required permission", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "authenticated",
      user: createMockUser([]),
      login: vi.fn(),
      logout: vi.fn(),
    });
    mockHasPermission.mockReturnValue(false);

    render(
      <ProtectedRoute permission="parts:delete">
        <div>Turbine Dispatch Console</div>
      </ProtectedRoute>,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "دسترسی به این بخش از سامانه برای شما مجاز نیست.",
    );
    expect(screen.queryByText("Turbine Dispatch Console")).toBeNull();
  });

  it("navigates to redirectTo route when user is not authorized", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "authenticated",
      user: createMockUser([]),
      login: vi.fn(),
      logout: vi.fn(),
    });
    mockHasPermission.mockReturnValue(false);

    render(
      <ProtectedRoute
        permission="parts:delete"
        redirectTo="/forbidden"
      >
        <div>Turbine Dispatch Console</div>
      </ProtectedRoute>,
    );

    expect(mockNavigate).toHaveBeenCalledWith("/forbidden");
    expect(screen.queryByText("Turbine Dispatch Console")).toBeNull();
  });

  it("renders protected content when user has single required permission", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "authenticated",
      user: createMockUser(["parts:read"]),
      login: vi.fn(),
      logout: vi.fn(),
    });
    mockHasPermission.mockImplementation((perm: string) => perm === "parts:read");

    render(
      <ProtectedRoute permission="parts:read">
        <div>Helicopter Rotor Blade Inventory</div>
      </ProtectedRoute>,
    );

    expect(
      screen.getByText("Helicopter Rotor Blade Inventory"),
    ).toBeInTheDocument();
  });

  it("requires all permissions when requireAll is set to true", () => {
    vi.spyOn(AuthContextModule, "useAuth").mockReturnValue({
      status: "authenticated",
      user: createMockUser(["parts:read"]),
      login: vi.fn(),
      logout: vi.fn(),
    });
    mockHasPermission.mockImplementation((perm: string) => perm === "parts:read");

    render(
      <ProtectedRoute
        permissions={["parts:read", "parts:update"]}
        requireAll={true}
        fallback={<div>Missing Write Access</div>}
      >
        <div>Admin Avionics Calibration</div>
      </ProtectedRoute>,
    );

    expect(screen.getByText("Missing Write Access")).toBeInTheDocument();
    expect(screen.queryByText("Admin Avionics Calibration")).toBeNull();
  });
});