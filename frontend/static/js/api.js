/**
 * PlacePath Central REST API Client
 * Handles fetch(), session cookies, Flask-WTF CSRF tokens, error normalization,
 * session expiration, and duplicate submission prevention.
 */

import { API_CONFIG, API_ENDPOINTS, APP_ROUTES } from "./config.js";

let cachedCsrfToken = null;
const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiError extends Error {
  constructor(message, { status = 0, code = "REQUEST_ERROR", details = {} } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function getMetaCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  const value = meta?.getAttribute("content")?.trim();
  if (!value || value.includes("{{")) return null;
  return value;
}

export async function ensureCsrfToken(forceRefresh = false) {
  if (!forceRefresh) {
    const metaToken = getMetaCsrfToken();
    if (metaToken) {
      cachedCsrfToken = metaToken;
      return cachedCsrfToken;
    }
    if (cachedCsrfToken) return cachedCsrfToken;
  }

  try {
    const res = await fetch(`${API_CONFIG.BASE_URL}${API_ENDPOINTS.AUTH.CSRF}`, {
      method: "GET",
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    if (!res.ok) return null;
    const payload = await res.json();
    cachedCsrfToken = payload?.data?.csrf_token || null;
    return cachedCsrfToken;
  } catch {
    return null;
  }
}

function buildUrl(endpoint, params = null) {
  const normalized = endpoint.startsWith("http")
    ? endpoint
    : `${API_CONFIG.BASE_URL}${endpoint}`;

  if (!params) return normalized;
  const url = new URL(normalized, window.location.origin);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, String(value));
    }
  });
  return url.toString();
}

export async function apiRequest(endpoint, options = {}) {
  const {
    method = "GET",
    body = null,
    params = null,
    headers = {},
    redirectOn401 = true,
  } = options;

  const upperMethod = method.toUpperCase();
  const isFormData = body instanceof FormData;
  const requestHeaders = {
    Accept: "application/json",
    ...headers,
  };

  if (!isFormData && body !== null && !requestHeaders["Content-Type"]) {
    requestHeaders["Content-Type"] = "application/json";
  }

  if (MUTATING_METHODS.has(upperMethod)) {
    const csrfToken = await ensureCsrfToken();
    if (csrfToken) {
      requestHeaders["X-CSRFToken"] = csrfToken;
    }
  }

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), API_CONFIG.TIMEOUT_MS);

  let response;
  try {
    response = await fetch(buildUrl(endpoint, params), {
      method: upperMethod,
      credentials: "include",
      headers: requestHeaders,
      body:
        body === null
          ? undefined
          : isFormData
          ? body
          : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    window.clearTimeout(timeoutId);
    if (err.name === "AbortError") {
      throw new ApiError("Request timed out. Please check your connection and try again.", {
        code: "TIMEOUT",
      });
    }
    throw new ApiError(
      "Unable to reach the PlacePath backend server. Ensure the Flask API is running.",
      { code: "NETWORK_ERROR" }
    );
  }

  window.clearTimeout(timeoutId);

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    const errObj = typeof payload?.error === "object" && payload?.error !== null ? payload.error : {};
    const rawDetails = errObj.details ?? payload?.details ?? {};
    const details = Array.isArray(rawDetails)
      ? Object.fromEntries(rawDetails.map((d) => [d.field, d.issue || d.message]))
      : rawDetails;
    const message =
      errObj.message ||
      payload?.message ||
      (response.status === 401
        ? "Your session has expired. Please sign in again."
        : response.status === 403
        ? "You do not have permission to perform this action."
        : `Request failed with status ${response.status}.`);

    if (response.status === 401 && redirectOn401) {
      const currentPath = window.location.pathname;
      const isAuthPage =
        currentPath.endsWith("/login") ||
        currentPath.endsWith("/login.html") ||
        currentPath.endsWith("/register") ||
        currentPath.endsWith("/register.html");
      if (!isAuthPage) {
        window.sessionStorage.setItem("pp_auth_notice", message);
        window.location.href = APP_ROUTES.LOGIN;
      }
    }

    throw new ApiError(message, {
      status: response.status,
      code: errObj.code || (typeof payload?.error === "string" ? payload.error : `HTTP_${response.status}`),
      details,
    });
  }

  return payload;
}

export const api = {
  get: (endpoint, params = null, opts = {}) =>
    apiRequest(endpoint, { ...opts, method: "GET", params }),
  post: (endpoint, body = {}, opts = {}) =>
    apiRequest(endpoint, { ...opts, method: "POST", body }),
  put: (endpoint, body = {}, opts = {}) =>
    apiRequest(endpoint, { ...opts, method: "PUT", body }),
  patch: (endpoint, body = {}, opts = {}) =>
    apiRequest(endpoint, { ...opts, method: "PATCH", body }),
  delete: (endpoint, opts = {}) =>
    apiRequest(endpoint, { ...opts, method: "DELETE" }),
};

/**
 * Prevents duplicate submissions while an async request is in flight.
 */
export function withSubmitLock(buttonEl, asyncFn) {
  return async (...args) => {
    if (buttonEl?.dataset.submitting === "true") return null;
    if (buttonEl) buttonEl.dataset.submitting = "true";
    try {
      return await asyncFn(...args);
    } finally {
      if (buttonEl) delete buttonEl.dataset.submitting;
    }
  };
}
