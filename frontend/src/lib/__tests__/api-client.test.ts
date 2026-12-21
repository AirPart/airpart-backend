import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  api,
  getAccessToken,
  logoutRequest,
  refreshAccessToken,
  setAccessToken,
} from "../api-client";

describe("API Client & Session Management", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    setAccessToken(null);
    window.sessionStorage.clear();
    window.localStorage.clear();
  });

  afterEach(() => {
    setAccessToken(null);
    window.sessionStorage.clear();
    window.localStorage.clear();
  });

  it("should send GET request with Authorization Bearer header when token exists", async () => {
    setAccessToken("secret-test-token-123");
    const mockData = { status: "ok" };

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        text: async () => JSON.stringify(mockData),
      }),
    );

    const result = await api.get<{ status: string }>("/health");

    expect(result).toEqual(mockData);
    expect(fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: "Bearer secret-test-token-123",
        }),
      }),
    );
  });

  it("should handle refresh storm: only 1 refresh request for multiple concurrent 401s", async () => {
    setAccessToken("expired-token");

    const mockData = { id: 101 };
    const newAccessToken = "new-fresh-access-token";

    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const authHeader = (init?.headers as Record<string, string>)?.["Authorization"];

      if (url.includes("/auth/refresh")) {
        expect(init?.credentials).toBe("include");
        return {
          ok: true,
          text: async () => JSON.stringify({ access: newAccessToken }),
        } as Response;
      }

      if (authHeader === `Bearer ${newAccessToken}`) {
        return {
          ok: true,
          text: async () => JSON.stringify(mockData),
        } as Response;
      }

      return {
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Token expired" }),
      } as Response;
    });

    vi.stubGlobal("fetch", fetchMock);

    const [res1, res2, res3] = await Promise.all([
      api.get("/parts/1"),
      api.get("/parts/2"),
      api.get("/parts/3"),
    ]);

    expect(res1).toEqual(mockData);
    expect(res2).toEqual(mockData);
    expect(res3).toEqual(mockData);

    const refreshCalls = fetchMock.mock.calls.filter((call) =>
      String(call[0]).includes("/auth/refresh"),
    );
    expect(refreshCalls.length).toBe(1);

    expect(getAccessToken()).toBe(newAccessToken);
  });

  it("should clear the access token and throw ApiError when refresh fails", async () => {
    setAccessToken("expired-token");

    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes("/auth/refresh") && init?.method === "DELETE") {
        return {
          ok: true,
          status: 204,
          text: async () => "",
        } as Response;
      }

      if (url.includes("/auth/refresh")) {
        return {
          ok: false,
          status: 401,
          text: async () => JSON.stringify({ detail: "Token is blacklisted" }),
        } as Response;
      }

      return {
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Token expired" }),
      } as Response;
    });

    vi.stubGlobal("fetch", fetchMock);

    await expect(api.get("/parts/1")).rejects.toThrow();

    expect(getAccessToken()).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/auth/refresh"),
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("should expire session cookie when the retried request returns 401", async () => {
    setAccessToken("expired-token");

    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (url.includes("/auth/refresh") && init?.method === "DELETE") {
        return {
          ok: true,
          status: 204,
          text: async () => "",
        } as Response;
      }

      if (url.includes("/auth/refresh")) {
        return {
          ok: true,
          text: async () => JSON.stringify({ access: "new-access-token" }),
        } as Response;
      }

      return {
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Unauthorized" }),
      } as Response;
    });

    vi.stubGlobal("fetch", fetchMock);

    await expect(api.get("/parts/1")).rejects.toThrow();

    expect(getAccessToken()).toBeNull();
    expect(
      fetchMock.mock.calls.filter(([url]) => String(url).endsWith("/parts/1")),
    ).toHaveLength(2);
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/auth/refresh"),
      expect.objectContaining({ method: "DELETE", credentials: "include" }),
    );
  });

  it("should deduplicate concurrent direct refresh calls", async () => {
    const fetchMock = vi.fn(async () => ({
      ok: true,
      text: async () => JSON.stringify({ access: "shared-access-token" }),
    }));
    vi.stubGlobal("fetch", fetchMock);

    const [first, second] = await Promise.all([
      refreshAccessToken(),
      refreshAccessToken(),
    ]);

    expect(first).toBe("shared-access-token");
    expect(second).toBe("shared-access-token");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("should use cookie credentials without persisting refresh tokens in browser storage", async () => {
    setAccessToken("expired-token");

    const newAccessToken = "cookie-based-new-access-token";
    const mockData = { id: 303 };
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const authHeader = (init?.headers as Record<string, string>)?.["Authorization"];

      if (url.includes("/auth/refresh")) {
        expect(init?.credentials).toBe("include");
        expect(init?.body).toBeUndefined();
        return {
          ok: true,
          text: async () => JSON.stringify({ access: newAccessToken }),
        } as Response;
      }

      if (authHeader === `Bearer ${newAccessToken}`) {
        return {
          ok: true,
          text: async () => JSON.stringify(mockData),
        } as Response;
      }

      return {
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Token expired" }),
      } as Response;
    });

    vi.stubGlobal("fetch", fetchMock);

    const result = await api.get<{ id: number }>("/parts/303");

    expect(result).toEqual(mockData);
    expect(getAccessToken()).toBe(newAccessToken);
    expect(window.sessionStorage.getItem("airpart.refresh_token")).toBeNull();
    expect(window.localStorage.getItem("airpart.refresh_token")).toBeNull();
  });

  it("should clear local state and call DELETE /auth/refresh on logout", async () => {
    setAccessToken("active-token");
    const fetchMock = vi.fn(async () => ({
      ok: true,
      status: 204,
      text: async () => "",
    } as Response));
    vi.stubGlobal("fetch", fetchMock);

    await logoutRequest();

    expect(getAccessToken()).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/auth/refresh"),
      expect.objectContaining({
        method: "DELETE",
        credentials: "include",
      }),
    );
  });
});
