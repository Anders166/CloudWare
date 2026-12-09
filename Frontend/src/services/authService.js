const configuredApiBaseUrl = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const API_BASE_URL = (
  configuredApiBaseUrl.startsWith("http")
    ? configuredApiBaseUrl
    : `https://${configuredApiBaseUrl}`
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
  } catch {
    throw new Error("No fue posible conectarse con el servidor. Inténtalo de nuevo más tarde.");
  }

  const data = await response.json();
  if (!response.ok) {
    const message = typeof data.detail === "string"
      ? data.detail
      : "No se pudo completar la solicitud.";
    throw new ApiError(response.status, message);
  }
  return data;
}

export function signIn(credentials) {
  return apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export function registerAccount(details) {
  return apiRequest("/auth/register", {
    method: "POST",
    body: JSON.stringify(details),
  });
}

export function requestPasswordRecovery(email) {
  return apiRequest("/auth/recover-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(token, password) {
  return apiRequest("/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}

export function fetchCurrentUser(token) {
  return apiRequest("/auth/me", {
    headers: { Authorization: `Bearer ${token}` },
  });
}
