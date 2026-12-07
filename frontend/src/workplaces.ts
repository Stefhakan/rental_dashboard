import type { WorkPlace } from './types'

// Addresses must match WORKPLACE_ADDRESSES in backend/app/workplaces.py.
export const WORKPLACES: { value: WorkPlace; label: string; address: string }[] = [
  { value: 'stefan-work', label: 'Stefan', address: 'TBD' },
  { value: 'kim-work', label: 'Kim', address: 'TBD' },
]
