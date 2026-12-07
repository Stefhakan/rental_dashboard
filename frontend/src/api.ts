import type {
  Filters,
  Property,
  PropertyCreate,
  PropertyListResponse,
} from './types'

/**
 * Vite proxies `/api` to the FastAPI server (see vite.config.ts), so relative
 * URLs work in dev. Set VITE_API_BASE_URL to point at another host in prod.
 */
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

export class ApiError extends Error {
  readonly status?: number

  constructor(message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function buildQuery(filters: Filters): string {
  const params = new URLSearchParams({
    min_rent: String(filters.minRent),
    max_rent: String(filters.maxRent),
    min_bedrooms: String(filters.minBedrooms),
    sort: filters.sort,
  })
  // Always sent: unlike cats_allowed, it always has a value.
  params.set('commute_to', filters.commuteTo)
  // Only constrain on pets when the filter is actually on, so the backend can
  // treat an absent param as "don't care".
  if (filters.catsAllowed) params.set('cats_allowed', 'true')
  return params.toString()
}

export async function fetchProperties(
  filters: Filters,
  signal?: AbortSignal,
): Promise<PropertyListResponse> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}/api/properties?${buildQuery(filters)}`, {
      headers: { Accept: 'application/json' },
      signal,
    })
  } catch (cause) {
    if (signal?.aborted) throw cause
    throw new ApiError('Could not reach the API. Is the FastAPI server running?')
  }

  if (!response.ok) {
    throw new ApiError(
      `The API responded with ${response.status} ${response.statusText}.`,
      response.status,
    )
  }

  return (await response.json()) as PropertyListResponse
}

/**
 * FastAPI sends `detail` as a plain string for errors the app raises (409) and
 * as a list of field errors when validation fails (422). Turn either into text
 * a person can read.
 */
async function errorMessage(response: Response): Promise<string> {
  const fallback = `The API responded with ${response.status} ${response.statusText}.`
  let body: unknown
  try {
    body = await response.json()
  } catch {
    return fallback
  }
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const lines = detail.map((item: { loc?: unknown[]; msg?: string }) => {
      // loc looks like ["body", "distances", "work_minutes"]; drop "body".
      const field = (item.loc ?? []).filter((part) => part !== 'body').join(' → ')
      return field ? `${field}: ${item.msg}` : String(item.msg)
    })
    if (lines.length > 0) return lines.join('\n')
  }
  return fallback
}

export async function createProperty(input: PropertyCreate): Promise<Property> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}/api/properties`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    })
  } catch {
    throw new ApiError('Could not reach the API. Is the FastAPI server running?')
  }

  if (!response.ok) {
    throw new ApiError(await errorMessage(response), response.status)
  }

  return (await response.json()) as Property
}
