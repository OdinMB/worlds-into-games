import type { ReactNode } from 'react'

/** The book's two pages side by side. Plain for now; milestone 3 dresses it as the paper book. */
export function Spread({ left, right }: { left: ReactNode; right: ReactNode }) {
  return (
    <div className="mx-auto grid max-w-6xl grid-cols-2 gap-8 p-6 text-umber">
      <section className="min-w-0 space-y-4">{left}</section>
      <section className="min-w-0 space-y-4">{right}</section>
    </div>
  )
}
