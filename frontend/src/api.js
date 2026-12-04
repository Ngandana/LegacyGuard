/**
 * Single place that knows how to talk to the FastAPI backend.
 *
 * Authentication in the prototype is the X-User-Id header described in the
 * design report (Section 3.2.3); the two seeded users map to the two actors in
 * the Figure 6 actor model.
 */
const BASE = import.meta.env.VITE_API ?? "http://localhost:8000";

export const USERS = { developer: 1, reviewer: 2 };

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", body, as = "reviewer", signal } = {}) {
  let res;
  try {
    res = await fetch(BASE + path, {
      method,
      signal,
      headers: { "Content-Type": "application/json", "X-User-Id": USERS[as] },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    // fetch() only rejects when the request never reached the server.
    throw new ApiError(`Cannot reach the API at ${BASE}. Is the backend running?`, 0);
  }
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(payload.detail || res.statusText || "Request failed", res.status);
  return payload;
}

export const api = {
  base: BASE,
  health: () => request("/health"),
  users: () => request("/users"),
  findings: (status) => request(status ? `/findings?status=${encodeURIComponent(status)}` : "/findings"),
  groups: () => request("/findings/groups"),
  finding: (id) => request(`/findings/${id}`),
  // background: the API answers at once and the console follows progress live.
  scan: (repoPath) =>
    request("/scans", { method: "POST", body: { repo_path: repoPath, background: true }, as: "developer" }),
  scanStatus: (id) => request(`/scans/${id}`),
  scans: (limit = 5) => request(`/scans?limit=${limit}`),
  activity: (after = 0, limit = 30) => request(`/activity?after=${after}&limit=${limit}`),
  decide: (id, decision, feedback) =>
    request(`/findings/${id}/decision`, { method: "POST", body: { decision, feedback }, as: "reviewer" }),
  audit: (id) => request(`/audit/${id}`),
  verifyChain: () => request("/audit/verify"),
};
