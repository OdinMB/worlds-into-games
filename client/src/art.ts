// The game's paper cut-out illustrations, served from public/art/ and keyed by content id, and
// the lookups that resolve an id to its art or what stands in for it. They are WebP copies of the
// generated PNGs; the first set of those also serves as the style kit's references
// (.claude/skills/narrative-rogue-style/assets/paper/). Content without art yet has no entry, so
// callers fall back.

const ART = '/art'

/** Crew portraits, by crew id (content/data/salt_caravan/crew.yaml). */
export const crewArt: Readonly<Record<string, string>> = {
  amastan: `${ART}/crew/amastan.webp`,
  daoud: `${ART}/crew/daoud.webp`,
  farida: `${ART}/crew/farida.webp`,
  halima: `${ART}/crew/halima.webp`,
  idir: `${ART}/crew/idir.webp`,
  musa: `${ART}/crew/musa.webp`,
  nour: `${ART}/crew/nour.webp`,
  selma: `${ART}/crew/selma.webp`,
  tiziri: `${ART}/crew/tiziri.webp`,
  zaid: `${ART}/crew/zaid.webp`,
}

/** Loadout items, by item id (content/data/salt_caravan/items.yaml). */
export const itemArt: Readonly<Record<string, string>> = {
  'acacia-gum': `${ART}/items/acacia-gum.webp`,
  'blue-beads': `${ART}/items/blue-beads.webp`,
  'brass-mirror': `${ART}/items/brass-mirror.webp`,
  'cargo-salt-cake': `${ART}/items/cargo-salt-cake.webp`,
  'clay-lamp': `${ART}/items/clay-lamp.webp`,
  'copper-camel-bell': `${ART}/items/copper-camel-bell.webp`,
  'frame-drum': `${ART}/items/frame-drum.webp`,
  'hem-needle': `${ART}/items/hem-needle.webp`,
  'iron-spade': `${ART}/items/iron-spade.webp`,
  'letter-of-passage': `${ART}/items/letter-of-passage.webp`,
  'palm-rope': `${ART}/items/palm-rope.webp`,
  'purse-of-copper': `${ART}/items/purse-of-copper.webp`,
  'sour-milk-skin': `${ART}/items/sour-milk-skin.webp`,
  'tally-cord': `${ART}/items/tally-cord.webp`,
  'three-string-lute': `${ART}/items/three-string-lute.webp`,
  'well-water-gourd': `${ART}/items/well-water-gourd.webp`,
}

/** Rite emblems, by rite id (content/data/salt_caravan/rites.yaml). */
export const riteArt: Readonly<Record<string, string>> = {
  'ask-leave-aloud': `${ART}/rites/ask-leave-aloud.webp`,
  'bury-a-loaf': `${ART}/rites/bury-a-loaf.webp`,
  'count-the-shares': `${ART}/rites/count-the-shares.webp`,
  'salt-ring': `${ART}/rites/salt-ring.webp`,
  'silent-hour': `${ART}/rites/silent-hour.webp`,
  'smoke-the-robes': `${ART}/rites/smoke-the-robes.webp`,
}

/** Custom emblems, by custom id (content/data/salt_caravan/customs.yaml). */
export const customArt: Readonly<Record<string, string>> = {
  'debts-said-plain': `${ART}/customs/debts-said-plain.webp`,
  'first-water-to-the-ground': `${ART}/customs/first-water-to-the-ground.webp`,
  'no-strangers-salt': `${ART}/customs/no-strangers-salt.webp`,
  'no-true-names': `${ART}/customs/no-true-names.webp`,
  'no-whistling-after-dark': `${ART}/customs/no-whistling-after-dark.webp`,
  'none-left-behind': `${ART}/customs/none-left-behind.webp`,
}

/** Gift emblems, by trait id (the traits in crew.yaml); scars have none. */
export const traitArt: Readonly<Record<string, string>> = {
  'amastan-always-first': `${ART}/traits/amastan-always-first.webp`,
  'amastan-star-reader': `${ART}/traits/amastan-star-reader.webp`,
  'amastan-wary-at-night': `${ART}/traits/amastan-wary-at-night.webp`,
  'daoud-iron-faith': `${ART}/traits/daoud-iron-faith.webp`,
  'daoud-short-temper': `${ART}/traits/daoud-short-temper.webp`,
  'daoud-strong-back': `${ART}/traits/daoud-strong-back.webp`,
  'farida-appraisers-eye': `${ART}/traits/farida-appraisers-eye.webp`,
  'farida-born-haggler': `${ART}/traits/farida-born-haggler.webp`,
  'halima-camel-tongue': `${ART}/traits/halima-camel-tongue.webp`,
  'halima-few-words': `${ART}/traits/halima-few-words.webp`,
  'idir-new-hand': `${ART}/traits/idir-new-hand.webp`,
  'idir-quick-feet': `${ART}/traits/idir-quick-feet.webp`,
  'musa-proud-name': `${ART}/traits/musa-proud-name.webp`,
  'musa-ready-verse': `${ART}/traits/musa-ready-verse.webp`,
  'musa-work-whistle': `${ART}/traits/musa-work-whistle.webp`,
  'nour-counts-aloud': `${ART}/traits/nour-counts-aloud.webp`,
  'nour-ledger-mind': `${ART}/traits/nour-ledger-mind.webp`,
  'selma-lost-brother': `${ART}/traits/selma-lost-brother.webp`,
  'selma-water-keeper': `${ART}/traits/selma-water-keeper.webp`,
  'tiziri-dreamer': `${ART}/traits/tiziri-dreamer.webp`,
  'tiziri-water-sense': `${ART}/traits/tiziri-water-sense.webp`,
  'tiziri-well-kin': `${ART}/traits/tiziri-well-kin.webp`,
  'zaid-cooks-tongue': `${ART}/traits/zaid-cooks-tongue.webp`,
  'zaid-fire-gatherer': `${ART}/traits/zaid-fire-gatherer.webp`,
  'zaid-full-pot': `${ART}/traits/zaid-full-pot.webp`,
}

/** Challenge pictures, by the challenge's picture id (picture.id in challenges/*.yaml). */
export const challengeArt: Readonly<Record<string, string>> = {
  'challenge.empty-waystation.main': `${ART}/challenges/challenge.empty-waystation.main.webp`,
  'challenge.lender-of-shade.main': `${ART}/challenges/challenge.lender-of-shade.main.webp`,
  'challenge.noon-city.main': `${ART}/challenges/challenge.noon-city.main.webp`,
  'challenge.returning-string.main': `${ART}/challenges/challenge.returning-string.main.webp`,
  'challenge.seven-ropes.main': `${ART}/challenges/challenge.seven-ropes.main.webp`,
  'challenge.stranger-at-the-fire.main': `${ART}/challenges/challenge.stranger-at-the-fire.main.webp`,
  'challenge.wadi-wedding.main': `${ART}/challenges/challenge.wadi-wedding.main.webp`,
  'challenge.white-crust.main': `${ART}/challenges/challenge.white-crust.main.webp`,
}

/** Resting-place pictures, by place id (content/data/salt_caravan/resting_places.yaml); a place
 * without one shows the wild camp (`placePicture`). */
export const placeArt: Readonly<Record<string, string>> = {
  'herders-camp': `${ART}/places/herders-camp.webp`,
  'homeward-caravan': `${ART}/places/homeward-caravan.webp`,
  'kept-well': `${ART}/places/kept-well.webp`,
  'palm-oasis': `${ART}/places/palm-oasis.webp`,
  'ruined-waystation': `${ART}/places/ruined-waystation.webp`,
  'salt-market': `${ART}/places/salt-market.webp`,
}

/**
 * Episode tableaux, by the asks/forbids variant id they show. Content has no picture id for
 * these yet.
 */
export const tableauArt: Readonly<Record<string, string>> = {
  'lender-of-shade-asks-water-at-the-root': `${ART}/tableaux/lender-of-shade-asks-water-at-the-root.webp`,
}

/** A content id's art in one of the tables above, or undefined where it has none yet. */
export function artOf(art: Readonly<Record<string, string>>, id: string): string | undefined {
  return Object.hasOwn(art, id) ? art[id] : undefined
}

/** A resting place's picture, by place id, or the wild camp where it has none yet. */
export function placePicture(place: string): string {
  return artOf(placeArt, place) ?? uiArt.campWild
}

/** A rite's or a custom's emblem, by its id, or undefined where it has none yet. */
export function prepArt(id: string): string | undefined {
  return artOf(riteArt, id) ?? artOf(customArt, id)
}

/**
 * The art for a picture id an episode names: `crew.<id>`, `item.<id>`, `rite.<id>`,
 * `custom.<id>` and `challenge.<id>.main` have art; moods and vignettes have none yet.
 */
export function pictureArt(pictureId: string): string | undefined {
  const [kind, ...rest] = pictureId.split('.')
  const id = rest.join('.')
  const byKind: Readonly<Record<string, Readonly<Record<string, string>>>> = {
    crew: crewArt,
    item: itemArt,
    rite: riteArt,
    custom: customArt,
    challenge: challengeArt,
  }
  const art = Object.hasOwn(byKind, kind) ? byKind[kind] : undefined
  if (art === undefined || id === '') return undefined
  return artOf(art, kind === 'challenge' ? pictureId : id)
}

/**
 * The pictures a beat shows: those of its pictures that have art, else the actor's portrait,
 * else the challenge's plate. Never a broken image: missing art is left out.
 */
export function beatPictures(
  pictures: readonly string[],
  actorPortrait: string | undefined,
  plate: string | undefined,
): string[] {
  const shown = pictures.map(pictureArt).filter((art): art is string => art !== undefined)
  if (shown.length > 0) return shown
  const fallback = actorPortrait ?? plate
  return fallback === undefined ? [] : [fallback]
}

/** Interface art that belongs to no content id. */
export const uiArt = {
  /** The wild camp: tent, fire, well frame and a kneeling camel. */
  campWild: `${ART}/ui/camp-wild.webp`,
  /** The salt caravan on the road, camels in single file; a wide frieze. */
  friezeCaravan: `${ART}/ui/frieze-caravan.webp`,
  /** The arch ornament that frames a page's heading. */
  arch: `${ART}/ui/arch.webp`,
  /** A hanging lantern: an action left at a resting place, and the token of each action. */
  lantern: `${ART}/ui/lantern.webp`,
  /** The caravan setting off, camels loaded and turned to the road: the Set out button. */
  setOut: `${ART}/ui/set-out.webp`,
} as const
