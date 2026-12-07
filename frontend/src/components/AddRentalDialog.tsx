import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react'

import { ApiError, createProperty } from '../api'
import { scoreTier } from '../format'
import type { Property, PropertyCreate } from '../types'

/**
 * Number inputs are kept as strings while editing, so a half-typed "1." or an
 * emptied box doesn't get coerced to 0. They're converted on submit.
 */
interface FormState {
  neighborhood: string
  address: string
  rent: string
  bedrooms: string
  bathrooms: string
  sqft: string
  cats_allowed: boolean
  dogs_allowed: boolean
  stefan_work_minutes: string
  kim_work_minutes: string
  grocery_miles: string
  park_miles: string
  latitude: string
  longitude: string
  photo_url: string
  listing_url: string
  neighborhood_score: number
  amenities_score: number
}

/** The fields edited through plain text or number inputs. */
type TextField = {
  [K in keyof FormState]: FormState[K] extends string ? K : never
}[keyof FormState]

const EMPTY_FORM: FormState = {
  neighborhood: '',
  address: '',
  rent: '',
  bedrooms: '1',
  bathrooms: '1',
  sqft: '',
  cats_allowed: false,
  dogs_allowed: false,
  stefan_work_minutes: '',
  kim_work_minutes: '',
  grocery_miles: '',
  park_miles: '',
  latitude: '',
  longitude: '',
  photo_url: '',
  listing_url: '',
  neighborhood_score: 70,
  amenities_score: 70,
}

const optionalText = (value: string) => value.trim() || null
const optionalNumber = (value: string) =>
  value.trim() === '' ? null : Number(value)

function toPayload(form: FormState): PropertyCreate {
  return {
    neighborhood: form.neighborhood.trim(),
    address: form.address.trim(),
    rent: Number(form.rent),
    bedrooms: Number(form.bedrooms),
    bathrooms: Number(form.bathrooms),
    sqft: Number(form.sqft),
    cats_allowed: form.cats_allowed,
    dogs_allowed: form.dogs_allowed,
    photo_url: optionalText(form.photo_url),
    listing_url: optionalText(form.listing_url),
    latitude: optionalNumber(form.latitude),
    longitude: optionalNumber(form.longitude),
    distances: {
      stefan_work_minutes: optionalNumber(form.stefan_work_minutes),
      kim_work_minutes: optionalNumber(form.kim_work_minutes),
      grocery_miles: Number(form.grocery_miles),
      park_miles: Number(form.park_miles),
    },
    neighborhood_score: form.neighborhood_score,
    amenities_score: form.amenities_score,
  }
}

interface AddRentalDialogProps {
  onClose: () => void
  onCreated: (property: Property) => void
}

export function AddRentalDialog({ onClose, onCreated }: AddRentalDialogProps) {
  const [form, setForm] = useState<FormState>(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !saving) onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onClose, saving])

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) =>
    setForm((current) => ({ ...current, [key]: value }))

  /** Props for a plain text or number input bound to a string field. */
  const bind = (key: TextField) => ({
    id: `add-${key}`,
    name: key,
    value: form[key],
    onChange: (event: ChangeEvent<HTMLInputElement>) =>
      set(key, event.target.value),
  })

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const created = await createProperty(toPayload(form))
      onCreated(created)
    } catch (cause) {
      setError(
        cause instanceof ApiError
          ? cause.message
          : 'Something went wrong saving this rental.',
      )
      setSaving(false)
    }
  }

  return (
    <div className="overlay" onClick={() => !saving && onClose()}>
      <div
        className="dialog dialog-wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="add-rental-title"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="dialog-header">
          <h2 id="add-rental-title">Add Rental</h2>
          <button
            type="button"
            className="btn btn-ghost btn-small"
            onClick={onClose}
            disabled={saving}
          >
            Cancel
          </button>
        </header>

        <form className="form" onSubmit={handleSubmit}>
          <fieldset className="form-section">
            <legend>Listing</legend>
            <div className="form-grid">
              <label className="field field-wide" htmlFor="add-address">
                <span>Address</span>
                <input className="input" required autoFocus {...bind('address')} />
              </label>
              <label className="field field-wide" htmlFor="add-neighborhood">
                <span>Neighborhood</span>
                <input className="input" required {...bind('neighborhood')} />
              </label>
              <label className="field" htmlFor="add-rent">
                <span>Rent ($/mo)</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={1}
                  step={1}
                  {...bind('rent')}
                />
              </label>
              <label className="field" htmlFor="add-sqft">
                <span>Size (sqft)</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={1}
                  step={1}
                  {...bind('sqft')}
                />
              </label>
              <label className="field" htmlFor="add-bedrooms">
                <span>Bedrooms</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={0}
                  step={1}
                  {...bind('bedrooms')}
                />
              </label>
              <label className="field" htmlFor="add-bathrooms">
                <span>Bathrooms</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={0.5}
                  step={0.5}
                  {...bind('bathrooms')}
                />
              </label>
            </div>
            <div className="form-toggles">
              <PetToggle
                label="Cats allowed"
                checked={form.cats_allowed}
                onChange={(value) => set('cats_allowed', value)}
              />
              <PetToggle
                label="Dogs allowed"
                checked={form.dogs_allowed}
                onChange={(value) => set('dogs_allowed', value)}
              />
            </div>
          </fieldset>

          <fieldset className="form-section">
            <legend>
              Distances{' '}
              <span className="muted">
                — leave work minutes blank to auto-calculate (driving, no traffic)
              </span>
            </legend>
            <div className="form-grid">
              <label className="field" htmlFor="add-stefan_work_minutes">
                <span>Stefan work (min)</span>
                <input
                  className="input"
                  type="number"
                  placeholder="Auto"
                  min={0}
                  step={1}
                  {...bind('stefan_work_minutes')}
                />
              </label>
              <label className="field" htmlFor="add-kim_work_minutes">
                <span>Kim work (min)</span>
                <input
                  className="input"
                  type="number"
                  placeholder="Auto"
                  min={0}
                  step={1}
                  {...bind('kim_work_minutes')}
                />
              </label>
              <label className="field" htmlFor="add-grocery_miles">
                <span>Grocery (mi)</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={0}
                  step="any"
                  {...bind('grocery_miles')}
                />
              </label>
              <label className="field" htmlFor="add-park_miles">
                <span>Park (mi)</span>
                <input
                  className="input"
                  type="number"
                  required
                  min={0}
                  step="any"
                  {...bind('park_miles')}
                />
              </label>
            </div>
          </fieldset>

          <fieldset className="form-section">
            <legend>Your scores</legend>
            <ScoreSlider
              id="add-neighborhood_score"
              label="Neighborhood"
              value={form.neighborhood_score}
              onChange={(value) => set('neighborhood_score', value)}
            />
            <ScoreSlider
              id="add-amenities_score"
              label="Amenities"
              value={form.amenities_score}
              onChange={(value) => set('amenities_score', value)}
            />
          </fieldset>

          <fieldset className="form-section">
            <legend>
              Optional <span className="muted">— leave coordinates blank to look them up from the address</span>
            </legend>
            <div className="form-grid">
              <label className="field" htmlFor="add-latitude">
                <span>Latitude</span>
                <input
                  className="input"
                  type="number"
                  min={-90}
                  max={90}
                  step="any"
                  {...bind('latitude')}
                />
              </label>
              <label className="field" htmlFor="add-longitude">
                <span>Longitude</span>
                <input
                  className="input"
                  type="number"
                  min={-180}
                  max={180}
                  step="any"
                  {...bind('longitude')}
                />
              </label>
              <label className="field field-wide" htmlFor="add-listing_url">
                <span>Listing URL</span>
                <input className="input" type="url" {...bind('listing_url')} />
              </label>
              <label className="field field-wide" htmlFor="add-photo_url">
                <span>Photo URL</span>
                <input className="input" type="url" {...bind('photo_url')} />
              </label>
            </div>
          </fieldset>

          {error && (
            <div className="banner banner-error form-error" role="alert">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary btn-block"
            disabled={saving}
          >
            {saving ? 'Saving…' : 'Save rental'}
          </button>
        </form>
      </div>
    </div>
  )
}

interface PetToggleProps {
  label: string
  checked: boolean
  onChange: (value: boolean) => void
}

function PetToggle({ label, checked, onChange }: PetToggleProps) {
  return (
    <div className="filter">
      <span className="filter-label">{label}</span>
      <button
        type="button"
        className="toggle"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        onClick={() => onChange(!checked)}
      >
        <span className="toggle-knob" aria-hidden="true" />
      </button>
    </div>
  )
}

interface ScoreSliderProps {
  id: string
  label: string
  value: number
  onChange: (value: number) => void
}

/** A 0-100 slider colored with the same tiers the dashboard uses. */
function ScoreSlider({ id, label, value, onChange }: ScoreSliderProps) {
  return (
    <div className={`score-input tier-${scoreTier(value)}`}>
      <label className="score-label" htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className="score-slider"
        type="range"
        min={0}
        max={100}
        step={1}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      <output className="score-number" htmlFor={id}>
        {value}
      </output>
    </div>
  )
}
