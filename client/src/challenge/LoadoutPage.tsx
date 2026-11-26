import type { Catalogue, RunView, SetOutRequest } from '../api/types'
import { ExchangeControl } from '../camp/ExchangeControl'
import { onJob } from '../camp/night'
import {
  canCarry,
  canSetOut,
  canStepForward,
  MAX_CUSTOMS,
  setRite,
  setStance,
  stepBack,
  stepForward,
  toggleCarry,
  toggleCustom,
  toSetOutRequest,
  type LoadoutForm,
} from './loadout'

interface Props {
  run: RunView
  catalogue: Catalogue
  form: LoadoutForm
  onChange: (form: LoadoutForm) => void
  busy: boolean
  problems: string[]
  onSetOut: (request: SetOutRequest) => void
  onExchange: (member: string, item: string | null) => void
}

/** The right page before a threshold: who steps forward (marked when they worked tonight), how
 * they stand and what they carry, the rite and the customs, exchanging items, and Set out. The
 * form outlives the page, so a threshold left untold keeps the loadout as set. */
export function LoadoutPage(props: Props) {
  const { run, catalogue, form, onChange: setForm, busy, problems, onSetOut, onExchange } = props
  const crewName = new Map(catalogue.crew.map((member) => [member.id, member.name]))
  const itemName = new Map(catalogue.items.map((item) => [item.id, item.name]))
  const walking = run.crew.filter((member) => member.status !== 'lost')

  return (
    <>
      <h2 className="text-2xl font-bold">Who goes through</h2>
      <ul className="space-y-1">
        {walking.map((member) => {
          const forward = form.forward.some((slot) => slot.member === member.member)
          return (
            <li key={member.member} className="flex items-center gap-2">
              <button
                type="button"
                disabled={!forward && !canStepForward(form, run.crew, member.member)}
                onClick={() =>
                  setForm(
                    forward
                      ? stepBack(form, member.member)
                      : stepForward(form, run.crew, member.member),
                  )
                }
                className="rounded border border-far px-2 disabled:opacity-40"
              >
                {forward ? 'Step back' : 'Step forward'}
              </button>
              <span>
                {crewName.get(member.member) ?? member.member} ({member.status}
                {member.item && `, holds ${itemName.get(member.item) ?? member.item}`})
                {onJob(run, member.member) && ' · worked tonight; arrives Spent'}
              </span>
            </li>
          )
        })}
      </ul>

      {form.forward.map((slot) => {
        const holding = run.crew.find((m) => m.member === slot.member)?.item ?? null
        return (
          <fieldset key={slot.member} className="rounded border border-far p-2">
            <legend>{crewName.get(slot.member) ?? slot.member}</legend>
            <label className="block">
              Stance{' '}
              <select
                value={slot.stance ?? ''}
                onChange={(e) => setForm(setStance(form, slot.member, e.target.value))}
              >
                <option value="" disabled>
                  choose
                </option>
                {catalogue.stances.map((stance) => (
                  <option key={stance.id} value={stance.id}>
                    {stance.name}
                  </option>
                ))}
              </select>
            </label>
            {holding && (
              <label className="block">
                <input
                  type="checkbox"
                  checked={slot.carriesItem}
                  disabled={!slot.carriesItem && !canCarry(form, run.crew, slot.member)}
                  onChange={() => setForm(toggleCarry(form, run.crew, slot.member))}
                />{' '}
                Carries the {itemName.get(holding) ?? holding}
              </label>
            )}
          </fieldset>
        )
      })}

      <label className="block">
        Rite{' '}
        <select
          value={form.rite ?? ''}
          onChange={(e) => setForm(setRite(form, e.target.value || null))}
        >
          <option value="">none</option>
          {catalogue.rites.map((rite) => (
            <option key={rite.id} value={rite.id}>
              {rite.name}
            </option>
          ))}
        </select>
      </label>

      <fieldset>
        <legend>Customs sworn (up to {MAX_CUSTOMS})</legend>
        {catalogue.customs.map((custom) => {
          const sworn = form.customs.includes(custom.id)
          return (
            <label key={custom.id} className="block">
              <input
                type="checkbox"
                checked={sworn}
                disabled={!sworn && form.customs.length >= MAX_CUSTOMS}
                onChange={() => setForm(toggleCustom(form, custom.id))}
              />{' '}
              {custom.name}
            </label>
          )
        })}
      </fieldset>

      <fieldset className="space-y-1">
        <legend>Exchange items (free)</legend>
        {walking.map((member) => (
          <div key={member.member} className="flex items-center gap-2">
            {crewName.get(member.member) ?? member.member}
            <ExchangeControl
              run={run}
              catalogue={catalogue}
              member={member.member}
              busy={busy}
              onExchange={onExchange}
            />
          </div>
        ))}
      </fieldset>

      <button
        type="button"
        disabled={busy || !canSetOut(form, run.crew)}
        onClick={() => onSetOut(toSetOutRequest(form))}
        className="rounded bg-terracotta px-4 py-2 text-sand disabled:opacity-40"
      >
        Set out
      </button>
      {problems.length > 0 && (
        <ul className="text-terracotta">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      )}
    </>
  )
}
