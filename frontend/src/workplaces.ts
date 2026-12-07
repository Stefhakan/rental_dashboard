import type { WorkPlace } from './types'

// Addresses must match WORKPLACE_ADDRESSES in backend/app/workplaces.py.
export const WORKPLACES: { value: WorkPlace; label: string; address: string }[] = [
  { value: 'stefan-work', label: 'Stefan', address: '3 Morgan, Irvine, CA 92618' },
  { value: 'kim-work', label: 'Kim', address: '100 N Sepulveda Blvd, El Segundo, CA 90245' },
]
