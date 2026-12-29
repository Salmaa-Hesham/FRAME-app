let csrfToken = ''
let activeProfile: number | null = null

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}
export function setCsrfToken(value: string) {
  csrfToken = value
}
export function setProfileHeader(id: number | null) {
  activeProfile = id
}

function describe(value: unknown): string {
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(describe).join(' ')
  if (value && typeof value === 'object') {
    return Object.entries(value)
      .filter(([key]) => key !== 'request_id')
      .map(([key, item]) =>
        key === 'error' || key === 'detail' || key === 'non_field_errors'
          ? describe(item)
          : key.replaceAll('_', ' ') + ': ' + describe(item),
      )
      .join(' ')
  }
  return 'Something went wrong. Please try again.'
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (options.body) headers.set('Content-Type', 'application/json')
  if (activeProfile !== null && !headers.has('X-Profile-ID'))
    headers.set('X-Profile-ID', String(activeProfile))
  if (options.method && !['GET', 'HEAD'].includes(options.method.toUpperCase()))
    headers.set('X-CSRFToken', csrfToken)
  let response: Response
  try {
    response = await fetch('/api/v1' + path, {
      ...options,
      headers,
      credentials: 'same-origin',
      signal: options.signal ?? AbortSignal.timeout(10000),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(0, 'We couldn’t reach FRAME. Check your connection and try again.')
  }
  if (response.status === 204) return undefined as T
  const isJson = response.headers.get('content-type')?.includes('application/json')
  const body = isJson ? await response.json() : null
  if (!response.ok)
    throw new ApiError(
      response.status,
      body ? describe(body) : 'Your request couldn’t be completed. Refresh the page and try again.',
    )
  return body as T
}
export const api = {
  get: <T>(path: string, signal?: AbortSignal) => request<T>(path, { signal }),
  post: <T>(path: string, body: unknown, options: RequestInit = {}) =>
    request<T>(path, { ...options, method: 'POST', body: JSON.stringify(body) }),
  put: <T>(path: string, body: unknown = {}) =>
    request<T>(path, { method: 'PUT', body: JSON.stringify(body) }),
  patch: <T>(path: string, body: unknown) =>
    request<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path: string) => request<void>(path, { method: 'DELETE' }),
}
