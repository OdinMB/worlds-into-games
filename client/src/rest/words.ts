// How the book says a resting place's actions: what one costs, why one is not offered (restFlow's
// `whyNot`, in words, after its cost on its button), and what one taken gave, as the History has it: a line for each action,
// and for a recon one more for each find, its threshold's name first. history/busy.ts measures
// these words to know whether an entry fits a compact page.

import type { RestAction, RestLine, RunView } from '../api/types'
import { listed, type Names } from '../book/names'
import { whyNot, type WhyNot } from './restFlow'

/** What an action costs: nothing, or one item, a spare or one a walker carries (ADR-0038). */
export function costWords(action: RestAction): string {
  return action.cost > 0 ? 'an item' : 'free'
}

/** Why an action is not offered, as its cost line says it after the cost. */
export const WHY_NOT: Readonly<Record<WhyNot, string>> = {
  'visit closed': 'the stay is over',
  telling: 'the crew have set out',
  taken: 'taken',
  'no actions left': 'none left',
  'nothing to pay with': 'nothing to pay with',
  'nobody wounded': 'nobody wounded',
  'nothing to learn': 'all of it known',
}

/** An action's cost line: its cost, and why it is not offered where it is not; a taken action's
 * tag says it is taken. */
export function costLine(run: RunView, action: RestAction): string {
  const why = whyNot(run, action)
  return why === null || why === 'taken' ? costWords(action) : `${costWords(action)} · ${WHY_NOT[why]}`
}

/** An action taken in words: its line, and for a recon one line per find. */
export interface TakenWords {
  said: string
  finds: string[]
}

export function takenWords(line: RestLine, named: Names): TakenWords {
  const paid = line.paid === null ? null : named.item(line.paid)
  const paying = paid === null ? '' : `, paying the ${paid}`
  switch (line.kind) {
    case 'trade': {
      const gained = listed(line.gained.map((item) => named.item(item)))
      return { said: `Gained ${gained}${paid === null ? '' : ` for the ${paid}`}.`, finds: [] }
    }
    case 'tend': {
      const tended = listed(line.tended.map((one) => `${named.crew(one.member)}’s ${one.wound}`))
      return { said: `Tended ${tended}${paying}.`, finds: [] }
    }
    case 'learn': {
      const learned = line.learned === null ? 'nothing' : (named.prep(line.learned) ?? line.learned)
      return { said: `Learned ${learned}${paying}.`, finds: [] }
    }
    case 'recon':
      return {
        said: `${line.name}${paid === null ? '' : `, for the ${paid}`}:`,
        finds: [
          ...line.face_up.map((part) => `${part.name} · ${part.label}: ${part.facts}`),
          ...line.clues.map((clue) => `${clue.name}: “${clue.wording}”`),
        ],
      }
  }
}
