import { httpRequest, ApiError, type HttpRequestInit } from "./http";
import { tokenStorage } from "./token-storage";

type ApiRequestOptions = Omit<HttpRequestInit, "method" | "body" | "accessToken">;

let accessToken: string | null = null;
let refreshPromise: Promise<string | null> | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

async function performRefresh(): Promise<string | null> {
  try {
    const storedRefreshToken = tokenStorage.getRefreshToken();
    const body = storedRefreshToken ? { refresh: storedRefreshToken } : undefined;

    const response = await httpRequest<{ access: string; refresh?: string }>(
      "/auth/refresh",
      {
        method: "POST",
        body,
        credentials: "include",
      },
    );

    if (typeof response?.access === "string" && response.access.length > 0) {
      if (typeof response.refresh === "string" && response.refresh.length > 0) {
        tokenStorage.setRefreshToken(response.refresh);
      }
      setAccessToken(response.access);
      return response.access;
    }
  } catch {
    // Both a failed request and a missing access token invalidate the session.
  }

  setAccessToken(null);
  tokenStorage.clear();
  return null;
}

export function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = performRefresh().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

function getOrRefreshAccessToken(): Promise<string | null> {
  return refreshAccessToken();
}

async function request<T>(path: string, init: HttpRequestInit): Promise<T> {
  try {
    return await httpRequest<T>(path, {
      ...init,
      accessToken: getAccessToken(),
    });
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) {
      throw error;
    }

    const newToken = await getOrRefreshAccessToken();

    if (!newToken) {
      throw error;
    }

    return httpRequest<T>(path, { ...init, accessToken: newToken });
  }
}

export const api = {
  get: <T>(path: string, options?: ApiRequestOptions) =>
    request<T>(path, { ...options, method: "GET" }),
  post: <T>(path: string, body?: unknown, options?: ApiRequestOptions) =>
    request<T>(path, { ...options, method: "POST", body }),
  put: <T>(path: string, body?: unknown, options?: ApiRequestOptions) =>
    request<T>(path, { ...options, method: "PUT", body }),
  delete: <T>(path: string, options?: ApiRequestOptions) =>
    request<T>(path, { ...options, method: "DELETE" }),
};