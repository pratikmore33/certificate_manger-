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

export function jsonRequest(method, path, data) {
  return fetchJSON(path, { method, body: JSON.stringify(data) })
}

// Auth
export const loginUser = (email) =>
  jsonRequest('POST', '/api/auth/login', { email })

export const getMe = () => fetchJSON('/api/auth/me')

// Certification Requests
export const createRequest = (body) => jsonRequest('POST', '/api/requests', body)
export const getMyRequests = () => fetchJSON('/api/requests/me')
export const updateProgress = (id, body) => jsonRequest('PATCH', `/api/requests/${id}/progress`, body)

// User Profile
export const getMyCertifications = () => fetchJSON('/api/users/me/certifications')
export const getSuggestedCertifications = () => fetchJSON('/api/users/me/suggested-certifications')

// Manager Decision
export const getTeamRequests = () => fetchJSON('/api/requests/team')
export const getRequestDetail = (id) => fetchJSON(`/api/requests/${id}`)
export const decideRequest = (id, body) => jsonRequest('PATCH', `/api/requests/${id}/decision`, body)
export const getEmployeeContext = (requestId) => fetchJSON(`/api/requests/${requestId}/employee-context`)

// Reimbursement
export const uploadReimbursement = (requestId, formData) =>
  fetchJSON(`/api/requests/${requestId}/reimbursement`, { method: 'POST', body: formData })
export const verifyReimbursement = (requestId) =>
  jsonRequest('POST', `/api/requests/${requestId}/reimbursement/verify`, {})
export const getReimbursement = (requestId) =>
  fetchJSON(`/api/requests/${requestId}/reimbursement`)
export const decideReimbursement = (requestId, body) =>
  jsonRequest('PATCH', `/api/requests/${requestId}/reimbursement/decision`, body)

// Admin Analytics
export const getAllRequests = () => fetchJSON('/api/admin/requests')
export const getAnalyticsSummary = () => fetchJSON('/api/admin/analytics/summary')
export const getSkillAnalytics = () => fetchJSON('/api/admin/analytics/skills')
export const getTeamAnalytics = () => fetchJSON('/api/admin/analytics/teams')
export const getUserAnalytics = () => fetchJSON('/api/admin/analytics/users')
export const getTrendAnalytics = () => fetchJSON('/api/admin/analytics/trends')
export const getManagerAnalytics = () => fetchJSON('/api/manager/analytics')
export const getMyAnalytics = () => fetchJSON('/api/users/me/analytics')
