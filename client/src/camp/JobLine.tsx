import type { Catalogue, Job, SlotName } from '../api/types'

const PART_WORDS: Record<SlotName, string> = {
  asks: 'what it asks',
  forbids: 'what it forbids',
  third: 'its own part',
}

/** One job worked at a night, in plain words: who scouted which part, or who tended whom and
 * what it cost. `labels` names the parts where the page knows them. */
export function JobLine({
  job,
  catalogue,
  labels,
}: {
  job: Job
  catalogue: Catalogue
  labels?: Map<SlotName, string>
}) {
  const crewName = (id: string | null) =>
    catalogue.crew.find((member) => member.id === id)?.name ?? id ?? ''
  const itemName = (id: string) => catalogue.items.find((item) => item.id === id)?.name ?? id
  if (job.kind === 'scout') {
    const part = job.part ? (labels?.get(job.part) ?? PART_WORDS[job.part]) : 'a part'
    return (
      <>
        {crewName(job.member)} scouted {part.toLowerCase()}.
      </>
    )
  }
  const patient = job.patient === job.member ? 'their own wound' : crewName(job.patient)
  const paid = job.item ? `, paying the ${itemName(job.item)}` : ', the item waived by a good word'
  return (
    <>
      {crewName(job.member)} tended {patient}
      {paid}.
    </>
  )
}
