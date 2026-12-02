// Messages shown to the user for typical error codes of the backend.
const ERROR_MESSAGES = {
  404: 'Der Datensatz wurde nicht gefunden. Bitte die Seite neu laden.',
  422: 'Bitte die Eingaben prüfen.',
}

// Sends one request to the backend and returns the answer as JavaScript data.
// Errors become an Error with a readable message and the HTTP status code.
async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
      body: options.body ? JSON.stringify(options.body) : undefined,
    })
  } catch {
    // fetch only fails like this when no server answers at all.
    throw new Error('Der Server ist nicht erreichbar. Läuft das Backend?')
  }
  if (!response.ok) {
    const error = new Error(ERROR_MESSAGES[response.status] ?? 'Unerwarteter Fehler. Bitte erneut versuchen.')
    error.status = response.status
    throw error
  }
  // 204 No Content (e.g. after deleting) has no body to read.
  return response.status === 204 ? null : response.json()
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body }),
  put: (path, body) => request(path, { method: 'PUT', body }),
  patch: (path, body) => request(path, { method: 'PATCH', body }),
  delete: (path) => request(path, { method: 'DELETE' }),
}

// Builds "?q=...&stage=..." from an object and leaves out empty values.
export function queryString(params) {
  const filledParams = Object.entries(params).filter(([, value]) => value)
  return filledParams.length ? `?${new URLSearchParams(filledParams)}` : ''
}
