const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export function getToken(): string | null {
  return localStorage.getItem("verimeet_token");
}

export function setAuthSession(token: string, user: unknown) {
  localStorage.setItem("verimeet_token", token);
  localStorage.setItem("verimeet_user", JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem("verimeet_token");
  localStorage.removeItem("verimeet_user");
}

export function getStoredUser() {
  const raw = localStorage.getItem("verimeet_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      message = err.detail || message;
    } catch {
      // ignore
    }
    if (res.status === 401) {
      clearAuthSession();
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export function apiAssetUrl(path: string): string {
  return `${API_BASE}${path}`;
}
