const API_BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  listHcps: (q) => request(`/api/hcps${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getHcp: (id) => request(`/api/hcps/${id}`),
  listInteractions: (hcpId) =>
    request(`/api/interactions${hcpId ? `?hcp_id=${hcpId}` : ""}`),
  createInteraction: (data) =>
    request("/api/interactions", { method: "POST", body: JSON.stringify(data) }),
  updateInteraction: (id, data) =>
    request(`/api/interactions/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  agentChat: (data) =>
    request("/api/agent/chat", { method: "POST", body: JSON.stringify(data) }),
  summarize: (data) =>
    request("/api/agent/summarize", { method: "POST", body: JSON.stringify(data) }),
  seed: () => request("/api/agent/seed", { method: "POST" }),
};
