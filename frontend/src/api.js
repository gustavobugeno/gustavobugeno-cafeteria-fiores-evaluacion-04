const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
export const SESSION_EXPIRED_EVENT = "cafeteria:session-expired";

export function logout() {
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  localStorage.removeItem("user");
}

function expireSession() {
  logout();
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
}

export async function login(username, password) {
  const response = await fetch(`${API_URL}/api/auth/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) throw new Error("Credenciales incorrectas.");
  const data = await response.json();
  localStorage.setItem("access", data.access);
  localStorage.setItem("refresh", data.refresh);
  return data;
}

async function refreshToken() {
  const refresh = localStorage.getItem("refresh");
  if (!refresh) {
    expireSession();
    throw new Error("Sin sesión");
  }
  let response;
  try {
    response = await fetch(`${API_URL}/api/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
  } catch {
    expireSession();
    throw new Error("No se pudo renovar la sesión. Inicia sesión nuevamente.");
  }
  if (!response.ok) {
    expireSession();
    throw new Error("Sesión vencida. Inicia sesión nuevamente.");
  }
  const data = await response.json();
  localStorage.setItem("access", data.access);
  return data.access;
}

export async function api(path, options = {}) {
  const access = localStorage.getItem("access");
  if (!access) throw new Error("Sin sesión");
  const send = async (token) => fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
      Authorization: `Bearer ${token}`,
    },
  });
  let response = await send(access);
  if (response.status === 401) {
    const renewed = await refreshToken();
    response = await send(renewed);
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || "La operación no pudo completarse.");
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}
