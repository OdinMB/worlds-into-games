import type { Catalogue, RunView } from '../api/types'
import { exchangeOptions, type ExchangeOption } from './night'

interface Props {
  run: RunView
  catalogue: Catalogue
  member: string
  busy: boolean
  onExchange: (member: string, item: string | null) => void
}

/** One walking member's exchange: take a spare, swap with another walker, or put their item
 * down. Free, at the night and on the Challenge page alike. */
export function ExchangeControl({ run, catalogue, member, busy, onExchange }: Props) {
  const options = exchangeOptions(run, member)
  if (options.length === 0) return null
  const crewName = new Map(catalogue.crew.map((m) => [m.id, m.name]))
  const itemName = new Map(catalogue.items.map((item) => [item.id, item.name]))
  const name = crewName.get(member) ?? member

  function label(option: ExchangeOption): string {
    switch (option.kind) {
      case 'spare':
        return `take the ${itemName.get(option.item) ?? option.item} from the spares`
      case 'swap':
        return `swap for ${crewName.get(option.holder) ?? option.holder}'s ${
          itemName.get(option.item) ?? option.item
        }`
      case 'down':
        return 'put it down with the spares'
    }
  }

  return (
    <select
      value=""
      disabled={busy}
      aria-label={`Exchange for ${name}`}
      onChange={(event) => {
        const option = options[Number(event.target.value)]
        if (option) onExchange(member, option.item)
      }}
      className="rounded border border-far"
    >
      <option value="" disabled>
        exchange…
      </option>
      {options.map((option, index) => (
        <option key={`${option.kind}:${option.item ?? ''}`} value={index}>
          {label(option)}
        </option>
      ))}
    </select>
  )
}
