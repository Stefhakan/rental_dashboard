export interface Scores {
  commute: number
  price: number
  neighborhood: number
  amenities: number
}

export interface Distances {
  stefan_work_minutes: number
  kim_work_minutes: number
  grocery_miles: number
  park_miles: number
}

/** Mirrors DistancesCreate in models.py. Blank minutes = calculated by the backend (ORS driving). */
export interface DistancesCreate {
  stefan_work_minutes?: number | null
  kim_work_minutes?: number | null
  grocery_miles: number
  park_miles: number
}

export interface Property {
  id: string
  neighborhood: string
  address: string
  rent: number
  bedrooms: number
  bathrooms: number
  sqft: number
  cats_allowed: boolean
  dogs_allowed: boolean
  photo_url: string | null
  listing_url: string | null
  latitude: number | null
  longitude: number | null
  overall: number
  scores: Scores
  distances: Distances
}

export interface PropertyListResponse {
  /** Properties saved in total, before any filter is applied. */
  total: number
  /** Properties remaining after the requested filters. */
  count: number
  results: Property[]
}

export type SortKey =
  | 'overall'
  | 'price'
  | 'commute'
  | 'neighborhood'
  | 'amenities'

/** Mirrors `WorkPlace` in backend/app/workplaces.py. */
export type WorkPlace = 'stefan-work' | 'kim-work'

export type ViewMode = 'cards' | 'map' | 'table'

export interface Filters {
  minRent: number
  maxRent: number
  minBedrooms: number
  catsAllowed: boolean
  sort: SortKey
  commuteTo: WorkPlace
}

/**
 * What POST /api/properties accepts: no id and no computed scores, but the two
 * hand-judged scores the backend turns into `scores.neighborhood` and
 * `scores.amenities`. Mirrors `PropertyCreate` in backend/app/models.py.
 */
export interface PropertyCreate {
  neighborhood: string
  address: string
  rent: number
  bedrooms: number
  bathrooms: number
  sqft: number
  cats_allowed: boolean
  dogs_allowed: boolean
  photo_url?: string | null
  listing_url?: string | null
  latitude?: number | null
  longitude?: number | null
  distances: DistancesCreate
  neighborhood_score: number
  amenities_score: number
}
