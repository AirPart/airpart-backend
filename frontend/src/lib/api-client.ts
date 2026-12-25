import { httpRequest, ApiError, type HttpRequestInit } from "./http";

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
    const response = await httpRequest<{ access: string }>(
      "/auth/refresh",
      {
        method: "POST",
        credentials: "include",
      },
    );

    if (typeof response?.access === "string" && response.access.length > 0) {
      setAccessToken(response.access);
      return response.access;
    }
  } catch {
    // Both a failed request and a missing access token invalidate the session.
  }

  await logoutRequest();
  return null;
}

export async function logoutRequest(): Promise<void> {
  setAccessToken(null);
  try {
    await httpRequest("/auth/refresh", {
      method: "DELETE",
      credentials: "include",
    });
  } catch {
    // The local session is cleared even if the server cookie is already gone.
  }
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

    try {
      return await httpRequest<T>(path, { ...init, accessToken: newToken });
    } catch (retryError) {
      if (retryError instanceof ApiError && retryError.status === 401) {
        await logoutRequest();
      }
      throw retryError;
    }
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