import { renderHook } from "@testing-library/react";
import type { UserDto } from "@airpart/api-types";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useAuth } from "../AuthContext";
import { usePermission } from "../usePermission";

vi.mock("../AuthContext", () => ({
  useAuth: vi.fn(),
}));

const mockUseAuth = vi.mocked(useAuth);

const createMockUser = (
  permissions: UserDto["permissions"],
): UserDto => ({
  id: 1,
  username: "testuser",
  email: "test@example.com",
  role: "admin",
  domain: "airpart",
  is_superuser: false,
  permissions,
});

describe("usePermission Hook", () => {
  beforeEach(() => {
    mockUseAuth.mockReset();
  });

  it("returns true for existing permissions and false for missing ones", () => {
    mockUseAuth.mockReturnValue({
      user: createMockUser(["parts:read", "parts:create"]),
      status: "authenticated",
      login: vi.fn(),
      logout: vi.fn(),
    });

    const { result } = renderHook(() => usePermission());

    expect(result.current.hasPermission("parts:read")).toBe(true);
    expect(result.current.hasPermission("parts:create")).toBe(true);
    expect(result.current.hasPermission("parts:update")).toBe(false);
    expect(result.current.hasPermission("missing:permission")).toBe(false);
  });

  it("returns false when the user has an empty permissions list", () => {
    mockUseAuth.mockReturnValue({
      user: createMockUser([]),
      status: "authenticated",
      login: vi.fn(),
      logout: vi.fn(),
    });

    const { result } = renderHook(() => usePermission());

    expect(result.current.hasPermission("parts:read")).toBe(false);
    expect(result.current.hasAnyPermission(["parts:read", "parts:create"])).toBe(
      false,
    );
  });

  it("returns false when the user is anonymous", () => {
    mockUseAuth.mockReturnValue({
      user: null,
      status: "anonymous",
      login: vi.fn(),
      logout: vi.fn(),
    });

    const { result } = renderHook(() => usePermission());

    expect(result.current.hasPermission("parts:read")).toBe(false);
    expect(result.current.hasAnyPermission(["parts:read"])).toBe(false);
  });

  it("returns false while authentication is loading", () => {
    mockUseAuth.mockReturnValue({
      user: null,
      status: "loading",
      login: vi.fn(),
      logout: vi.fn(),
    });

    const { result } = renderHook(() => usePermission());

    expect(result.current.hasPermission("parts:read")).toBe(false);
    expect(result.current.hasAnyPermission(["parts:read"])).toBe(false);
  });

  it("checks whether the user has any requested permission", () => {
    mockUseAuth.mockReturnValue({
      user: createMockUser(["parts:read", "users:manage"]),
      status: "authenticated",
      login: vi.fn(),
      logout: vi.fn(),
    });

    const { result } = renderHook(() => usePermission());

    expect(
      result.current.hasAnyPermission(["parts:create", "parts:update"]),
    ).toBe(false);
    expect(
      result.current.hasAnyPermission(["parts:create", "parts:read"]),
    ).toBe(true);
    expect(
      result.current.hasAnyPermission(["users:manage", "other:permission"]),
    ).toBe(true);
    expect(result.current.hasAnyPermission([])).toBe(false);
  });
});