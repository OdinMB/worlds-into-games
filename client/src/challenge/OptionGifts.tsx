// A member's gifts in the who-picker: each its picture, its name and what it gives, side by side; on
// a small screen the names alone (challenge.css). What a gift costs stays with its badge.

import type { Trait } from '../api/types'
import { GiftPic } from '../book/paper'

export function OptionGifts({ traits }: { traits: Trait[] }) {
  return (
    <span className="opt-gifts">
      {traits.map((trait) => (
        <span key={trait.id} className="opt-gift">
          <GiftPic trait={trait.id} />
          <span>
            <span className="og-nm">{trait.name}</span> <span className="og-t">{trait.gift}</span>
          </span>
        </span>
      ))}
    </span>
  )
}
