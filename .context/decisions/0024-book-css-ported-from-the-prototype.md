---
id: ADR-0024
title: The book's look is the style kit's prototype stylesheet, ported whole as one global stylesheet over the Tailwind theme tokens, and components carry its class names
status: accepted
date: 2026-11-26
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [handover]
---

# ADR-0024 · The book's stylesheet is the prototype's, ported whole over the Tailwind tokens

## Context

Milestone 3 of the first playable (`.plans/completed/2026-11-26_first-playable-m3.md`) puts the
game in the book the owner chose ("Book look: Paper Proscenium" in `concept/decisions.md`). The
style kit (`.claude/skills/narrative-rogue-style/`) holds that look as a working prototype,
`prototypes/wings.html`, which wins over the kit's other files. Its CSS leans on deckled
`clip-path` polygons, container units and a container query that reshapes nearly every block at
once on a phone, layered `::before` and `::after` paper, and selectors that cross components
(`.card .item .chip > .pp`). Milestones 1 and 2 styled plain pages with Tailwind utilities.

## Decision

- **The prototype's CSS is ported, not rewritten.** It lives in `client/src/book/book.css`,
  imported once after Tailwind in `client/src/index.css`, with the prototype's selectors and
  values; the client's additions follow the prototype's names and sit beside the blocks they
  extend.
- **The palette lives in one place, the Tailwind theme.** `book.css`'s `:root` defines the
  prototype's colour names from the `@theme` tokens (`--umber: var(--color-umber)` and so on),
  and `sage` and `pale` joined `@theme` for it.
- **Components carry the prototype's class names** (`page`, `placard`, `card`, `fig-box`, `beat`,
  and so on); the paper pieces with no behaviour are small components in `book/paper.tsx`.
- **The deckles are generated once before the first render** by `book/deckle.ts`, from the
  prototype's seeds, into the same `--dk-*` custom properties on `:root`.
- **Tailwind keeps the tokens only.** No page keeps Tailwind layout classes, the crew pick and the
  run end included.

Taken in the milestone 3 plan, which Odin Mühlenbein approved on 2026-11-26.

## Consequences

- A change to the look starts in the prototype and is ported by selector; a diff between the two
  stylesheets shows the drift.
- `book.css` is one long global stylesheet (about 780 lines). Unlayered, it wins over Tailwind's
  preflight, which sits in `@layer base`.
- **Worse:** class names are not checked against the stylesheet; a misspelt class fails silently
  and is caught only by eye (the 844x390 and 1440x900 check in `.context/development.md`).
- **Worse:** where the game's real content outgrows the prototype's canned text, the client adds
  its own rules (the `.fit` scroller, the two-column jobs), which the prototype does not hold.

## Alternatives considered

- **Tailwind classes in each component.** The deckled clips, container units and `::before`
  layers would become long arbitrary-value strings that drift from the prototype, which stays
  the source of truth.
- **CSS modules per component.** The prototype's selectors cross components, and its compact
  container query touches nearly every block at once.
