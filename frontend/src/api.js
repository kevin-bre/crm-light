const ERROR_MESSAGES = {
  404: 'Der Datensatz wurde nicht gefunden. Bitte die Seite neu laden.',
  422: 'Bitte die Eingaben prüfen.',
}

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
      body: options.body ? JSON.stringify(options.body) : undefined,
    })
  } catch {
    throw new Error('Der Server ist nicht erreichbar. Läuft das Backend?')
  }
  if (!response.ok) {
    const error = new Error(ERROR_MESSAGES[response.status] ?? 'Unerwarteter Fehler. Bitte erneut versuchen.')
    error.status = response.status
    throw error
  }
  return response.status === 204 ? null : response.json()
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body }),
  put: (path, body) => request(path, { method: 'PUT', body }),
  patch: (path, body) => request(path, { method: 'PATCH', body }),
  delete: (path) => request(path, { method: 'DELETE' }),
}

export function queryString(params) {
  const filled = Object.entries(params).filter(([, value]) => value)
  return filled.length ? `?${new URLSearchParams(filled)}` : ''
}
