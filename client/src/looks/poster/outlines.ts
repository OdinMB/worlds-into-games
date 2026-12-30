// The poster's shapes: paper cut with one long snip a side, a little out of square, by the names
// book/deckle.ts gives the torn ones.

const PAGE = 'polygon(0 0,100% 0,100% 100%,0 100%)'
const LABEL = 'polygon(0 6%,98% 0,100% 94%,2% 100%)'
const RIBBON = 'polygon(0 10%,97% 0,100% 90%,3% 100%)'
const STRIP = 'polygon(0 4%,99% 0,100% 95%,1% 100%)'

export const outlines: Readonly<Record<string, string>> = {
  'page-l': PAGE,
  'page-r': PAGE,
  pa: 'polygon(0 3%,99% 0,100% 96%,1.2% 100%)',
  pb: 'polygon(0 0,100% 5%,98.6% 100%,.8% 95%)',
  pc: 'polygon(1% 0,100% 2.5%,98.8% 100%,0 97%)',
  chip: LABEL,
  wa: LABEL,
  chip2: 'polygon(2% 0,100% 8%,98% 100%,0 92%)',
  card: 'polygon(0 1.5%,98% 0,100% 98.5%,3% 100%)',
  pk: 'polygon(0 1%,99% 0,100% 99%,1% 100%)',
  tab: 'polygon(7% 0,100% 7%,96% 100%,0 100%)',
  cart: 'polygon(0 12%,97% 0,100% 86%,2.5% 100%)',
  ribbon: RIBBON,
  ticket: RIBBON,
  wa2: STRIP,
  torn: STRIP,
  'lantern-back': STRIP,
  'gift-a': 'polygon(6% 0,100% 8%,92% 100%,0 90%)',
  'gift-b': 'polygon(0 8%,92% 0,100% 94%,8% 100%)',
  'gift-c': 'polygon(10% 4%,96% 0,100% 90%,0 100%)',
  floor: 'polygon(0 20%,100% 0,100% 100%,0 100%)',
  // The end of a beam of light on the ground.
  pool: 'polygon(12% 0,88% 0,100% 100%,0 100%)',
}
