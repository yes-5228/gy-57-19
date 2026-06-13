const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api'

function buildURL(path, params) {
  if (!params) return `${API_BASE}${path}`
  const qs = new URLSearchParams(params).toString()
  return `${API_BASE}${path}?${qs}`
}

async function request(path, options = {}) {
  const { params, ...rest } = options
  const url = buildURL(path, params)
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...(rest.headers || {}),
    },
    ...rest,
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `HTTP ${response.status}`)
  }

  return response.json()
}

export const api = {
  get: (path, options) => request(path, options),
  post: (path, body, options) => request(path, { method: 'POST', body: JSON.stringify(body), ...options }),
  patch: (path, body) => request(path, { method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path) => request(path, { method: 'DELETE' }),
}
