// The game's paper cut-out illustrations, served from public/art/ and keyed by content id.
// The source PNGs live in the style kit (.claude/skills/narrative-rogue-style/assets/paper/);
// these are WebP copies of them. Content without art yet has no entry, so callers fall back.

const ART = '/art'

/** Crew portraits, by crew id (content/data/salt_caravan/crew.yaml). */
export const crewArt: Readonly<Record<string, string>> = {
  farida: `${ART}/crew/farida.webp`,
  halima: `${ART}/crew/halima.webp`,
  musa: `${ART}/crew/musa.webp`,
  nour: `${ART}/crew/nour.webp`,
  selma: `${ART}/crew/selma.webp`,
}

/** Loadout items, by item id (content/data/salt_caravan/items.yaml). */
export const itemArt: Readonly<Record<string, string>> = {
  'cargo-salt-cake': `${ART}/items/cargo-salt-cake.webp`,
  'copper-camel-bell': `${ART}/items/copper-camel-bell.webp`,
  'palm-rope': `${ART}/items/palm-rope.webp`,
  'tally-cord': `${ART}/items/tally-cord.webp`,
  'three-string-lute': `${ART}/items/three-string-lute.webp`,
  'well-water-gourd': `${ART}/items/well-water-gourd.webp`,
}

/** Trait emblems, by trait id (the traits in crew.yaml). */
export const traitArt: Readonly<Record<string, string>> = {
  'musa-work-whistle': `${ART}/traits/musa-work-whistle.webp`,
}

/** Challenge pictures, by the challenge's picture id (picture.id in challenges/*.yaml). */
export const challengeArt: Readonly<Record<string, string>> = {
  'challenge.lender-of-shade.main': `${ART}/challenges/challenge.lender-of-shade.main.webp`,
}

/**
 * Episode tableaux, by the asks/forbids variant id they show. Content has no picture id for
 * these yet.
 */
export const tableauArt: Readonly<Record<string, string>> = {
  'lender-of-shade-asks-water-at-the-root': `${ART}/tableaux/lender-of-shade-asks-water-at-the-root.webp`,
}

/** Interface art that belongs to no content id. */
export const uiArt = {
  /** The wild camp: tent, fire, well frame and a kneeling camel. */
  campWild: `${ART}/ui/camp-wild.webp`,
  /** The salt caravan on the road, camels in single file; a wide frieze. */
  friezeCaravan: `${ART}/ui/frieze-caravan.webp`,
  /** The arch ornament that frames a page's heading. */
  arch: `${ART}/ui/arch.webp`,
  /** A hanging lantern: one watch, or one lantern left. */
  lantern: `${ART}/ui/lantern.webp`,
} as const
