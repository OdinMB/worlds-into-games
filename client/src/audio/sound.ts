// The player's sound settings: whether the game sounds at all, and how loud its music (with the wind)
// and its effects are. Kept in this browser as the reading pace is (settings/pace.ts), and stored
// only once the player changes something. Whatever cannot be read, or is no volume, reads as the
// default, and settings that cannot be written still hold in memory for this visit.

import { useSyncExternalStore } from 'react'

import { readStored, writeStored } from '../storage'

export interface Sound {
  on: boolean
  /** Volumes in steps from 0, which is silent, to `LOUDEST`. */
  music: number
  effects: number
}

export const LOUDEST = 10

/** Music under the reading, effects above it: starting values, to be judged by ear. */
const DEFAULT: Sound = { on: true, music: 6, effects: 8 }

const KEY = 'salt-caravan.sound'

const listeners = new Set<() => void>()

/** The settings held; null until first asked for, when they are read from storage. */
let held: Sound | null = null

/** `stored` where it is a volume, else `otherwise`. */
function volume(stored: unknown, otherwise: number): number {
  const valid = Number.isInteger(stored) && (stored as number) >= 0 && (stored as number) <= LOUDEST
  return valid ? (stored as number) : otherwise
}

function parsed(text: string): Partial<Record<keyof Sound, unknown>> {
  try {
    const value: unknown = JSON.parse(text)
    return typeof value === 'object' && value !== null ? value : {}
  } catch {
    return {}
  }
}

function stored(): Sound {
  const kept = parsed(readStored(KEY) ?? '')
  return {
    on: typeof kept.on === 'boolean' ? kept.on : DEFAULT.on,
    music: volume(kept.music, DEFAULT.music),
    effects: volume(kept.effects, DEFAULT.effects),
  }
}

/** The settings now, read from storage the first time they are asked for; the same object until one
 * changes. */
export function getSound(): Sound {
  held ??= stored()
  return held
}

/** Changes the settings for this visit and the next, and tells everything that reads them. */
export function setSound(change: Partial<Sound>): void {
  held = { ...getSound(), ...change }
  writeStored(KEY, JSON.stringify(held))
  for (const listener of listeners) listener()
}

/** Calls `listener` whenever a setting changes, until the returned function is called. */
export function subscribeSound(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** The settings, the component drawing again whenever one changes. */
export function useSound(): Sound {
  return useSyncExternalStore(subscribeSound, getSound)
}
