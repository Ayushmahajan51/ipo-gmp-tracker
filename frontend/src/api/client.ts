// Base URL of the Django API. Empty = same origin (local dev through the Vite proxy).
// Vite replaces import.meta.env.VITE_* at BUILD time, like NEXT_PUBLIC_* in Next.js.
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type Params = Record<string, string | number | undefined>

export async function apiGet<T>(path: string, params: Params = {}): Promise<T> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') query.set(key, String(value))
  }
  const url = `${API_URL}${path}${query.size ? `?${query}` : ''}`
  const response = await fetch(url, { headers: { Accept: 'application/json' } })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new ApiError(response.status, body.error ?? body.detail ?? `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}
