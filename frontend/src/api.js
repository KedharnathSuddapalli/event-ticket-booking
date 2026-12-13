// Thin API client. Token is kept in localStorage; every call sends it as a Bearer JWT.
const BASE = import.meta.env.VITE_API_BASE || ''

export function getToken() { return localStorage.getItem('token') }
export function setSession(token, user) {
  localStorage.setItem('token', token)
  localStorage.setItem('user', JSON.stringify(user))
}
export function getUser() {
  try { return JSON.parse(localStorage.getItem('user')) } catch { return null }
}
export function clearSession() { localStorage.removeItem('token'); localStorage.removeItem('user') }

export async function api(path, options = {}) {
  const res = await fetch(BASE + path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}),
      ...(options.headers || {}),
    },
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`)
  return data
}
