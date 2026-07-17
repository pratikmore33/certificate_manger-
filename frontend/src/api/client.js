const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem('user') ?? 'null')
  } catch {
    return null
  }
}

export async function fetchJSON(path, init = {}) {
  const user = getStoredUser()
  const isFormData = init.body instanceof FormData

  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(user ? { 'X-User-Id': String(user.id) } : {}),
    ...(init.headers ?? {}),
  }

  const res = await fetch(BASE + path, { ...init, headers })

  if (res.status === 204) return null

  const body = await res.json()

  if (!res.ok) {
    const msg = Array.isArray(body.detail)
      ? body.detail.map((e) => e.msg).join('; ')
      : body.detail ?? `HTTP ${res.status}: ${res.statusText}`
    throw new Error(msg)
  }

  return body
}

export function jsonRequest(method, data) {
  return { method, body: JSON.stringify(data) }
}

// Auth
export const loginUser = (email) =>
  fetchJSON('/api/auth/login', jsonRequest('POST', { email }))

export const getMe = () => fetchJSON('/api/auth/me')
