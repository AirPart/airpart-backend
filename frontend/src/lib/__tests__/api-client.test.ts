import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  api,
  getAccessToken,
  refreshAccessToken,
  setAccessToken,
} from "../api-client";
import { tokenStorage } from "../token-storage";


describe("API Client & Session Management", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    setAccessToken(null);
    tokenStorage.clear();
  });

  afterEach(() => {
    setAccessToken(null);
    tokenStorage.clear();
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
      tokenStorage.setRefreshToken("valid-dummy-refresh-token");

      const mockData = { id: 101 };
      const newAccessToken = "new-fresh-access-token";

      const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
        const authHeader = (init?.headers as Record<string, string>)?.["Authorization"];

        if (url.includes("/auth/refresh")) {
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

    it("should clear tokens and throw ApiError when refresh fails", async () => {
    setAccessToken("expired-token");
    tokenStorage.setRefreshToken("invalid-or-blacklisted-refresh-token");

    const fetchMock = vi.fn(async (url: string) => {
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
    expect(tokenStorage.getRefreshToken()).toBeNull();
  });

  it("should deduplicate concurrent direct refresh calls", async () => {
    tokenStorage.setRefreshToken("old-refresh-token");
    const fetchMock = vi.fn(async () => ({
      ok: true,
      text: async () =>
        JSON.stringify({
          access: "shared-access-token",
          refresh: "rotated-refresh-token",
        }),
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

  it("should persist a rotated refresh token returned by /auth/refresh", async () => {
    setAccessToken("expired-token");
    tokenStorage.setRefreshToken("old-refresh-token");

    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const authHeader = (init?.headers as Record<string, string>)?.["Authorization"];

      if (url.includes("/auth/refresh")) {
        return {
          ok: true,
          text: async () =>
            JSON.stringify({
              access: "new-access-token",
              refresh: "rotated-refresh-token",
            }),
        } as Response;
      }

      if (authHeader === "Bearer new-access-token") {
        return {
          ok: true,
          text: async () => JSON.stringify({ id: 303 }),
        } as Response;
      }

      return {
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Token expired" }),
      } as Response;
    });

    vi.stubGlobal("fetch", fetchMock);

    await api.get("/parts/303");

    expect(tokenStorage.getRefreshToken()).toBe("rotated-refresh-token");
  });

  it("should attempt refresh using http-only cookie credentials even if storage has no token", async () => {
    setAccessToken("expired-token");
    tokenStorage.clear();

    const newAccessToken = "cookie-based-new-access-token";
    const mockData = { id: 202 };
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

    const result = await api.get<{ id: number }>("/parts/202");

    expect(result).toEqual(mockData);
    expect(getAccessToken()).toBe(newAccessToken);
  });
});