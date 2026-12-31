// Choosing from a picker without drawing it, for the unit tests of what a choice does.

import { expect } from 'vitest'

import type { PickerSpec } from '../book/usePicker'

/** The keys of the picker's rows, in the order they stand. */
export const keysOf = (spec: PickerSpec): string[] => spec.options.map(({ key }) => key)

/** The keys of the rows marked as chosen. */
export const chosenIn = (spec: PickerSpec): string[] => spec.options.filter(({ chosen }) => chosen).map(({ key }) => key)

/** Chooses the row with this key, by its place in the list, as the picker does. */
export function choose(spec: PickerSpec, key: string): void {
  const index = keysOf(spec).indexOf(key)
  expect(index, key).toBeGreaterThanOrEqual(0)
  spec.onChoose(index)
}
