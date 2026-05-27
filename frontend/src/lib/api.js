const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000"

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.status === 204 ? null : res.json()
}

export const getSessions = () => request("/api/v1/sessions")

export const createSession = (name = null) =>
  request("/api/v1/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  })

export const getSession = (id) => request(`/api/v1/sessions/${id}`)

export const deleteSession = (id) =>
  request(`/api/v1/sessions/${id}`, { method: "DELETE" })

export const sendMessage = (sessionId, message) =>
  request("/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
