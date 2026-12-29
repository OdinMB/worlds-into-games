---
id: ADR-0035
title: A spread's client-only styles live beside its component; book.css keeps the prototype port and the shared rules
status: accepted
date: 2026-11-29
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [handover]
---

# ADR-0035 · A spread's client-only styles live beside its component; book.css keeps the prototype port and the shared rules

## Context

ADR-0024 ported the style kit's prototype stylesheet whole into `client/src/book/book.css`, one
global stylesheet of about 780 lines, with the client's own rules beside the blocks they extend.
Each book build since added client rules there: about 960 lines after the gift pictures build,
which named the split as debt, and 1053 lines before this batch. The last follow-up
(`.plans/2026-11-28_build-followup.md`) called the split due and named the Crew spread's block as
the first to move, then Items and Rites & Customs. The batch planned in
`.plans/book-polish-and-two-gift-crew.md` (Phase 1) rewrote exactly those blocks and the Resting
place's.

The cascade order is fixed by the entry point: `main.tsx` imports `index.css`, which imports
Tailwind and then `book.css`, before any component, so a stylesheet a component imports loads after
every rule in `book.css`. No person's data is involved: this concerns the client's styles only.

## Decision

The client-only rules of a spread live in a plain stylesheet beside its component, imported at the
top of that component: `crew/crew.css` by `crew/CrewSpread.tsx` (the lineup, `.lineup` and
`.campfig`, and the right page's client rules: `.cr-head`, `.traits`, `.mark*`, `.marks-whole`,
the slips, `.carry-slip`, `.xicon` and the section labels, `.cr-sec`), `book/articles.css` by
`book/Article.tsx` (the Items and Rites & Customs entries, `.articles`, `.article`, `.art-*`, and
the carriers mark) and `rest/rest.css` by `rest/RestSpread.tsx` (`.heard*`, `.rest-head`,
`.rest-acts`, `.ra-*` and the lanterns' backing); a new spread starts that way, as the Settings
spread's `settings/settings.css` by `settings/SettingsSpread.tsx` does. A moved rule's compact-book override moves with
it, into the file's own container query. `book.css` keeps ADR-0024's prototype port, the
prototype's own rules for a spread included (its Camp spread's member page: `.trait`, `.gift`,
`.cost`, `.wound`, `.carries`, `.itemcard`, `.remem`; the lanterns), the tokens, and the rules
several spreads share: the titles, `.campstage` (Crew and Resting place), `.mark-read` (a gift
read whole, also the loadout card's reading), the whole/compact switch, the picker, and this
batch's new shared pieces (the gift badge blobs, the crew pick slots, the quiet slip, the Settings
tab glyph). The files are plain global CSS with the prototype's class names, not CSS modules, as
ADR-0024 chose. This narrows ADR-0024's "one global stylesheet" to the prototype's own sections and
the shared rules; the rest of ADR-0024 stands. The rest of the split, History, the Challenge and
the picker among it, stays a follow-up task.

Taken in the plan `.plans/book-polish-and-two-gift-crew.md`, whose decisions Odin Mühlenbein
confirmed on 2026-11-29.

## Consequences

- A spread's own look is found beside the component that draws it. `book.css` went from 1053 to
  about 880 lines with this batch's shared rules added; the three moved files hold about 130, 95
  and 77 lines, and the Settings spread's six.
  The prototype port stays in `book.css`, so a diff against the prototype still shows the drift,
  with fewer client rules in between.
- **Worse: a moved rule now comes later in the cascade than every rule in `book.css`.** Anything
  `book.css` used to override by order had to move with it or be restated: the compact-book
  overrides of the moved rules went into each file's own container query, the reduced-motion rule
  for `.campfig` moved to `crew.css`, and `rest.css` restates `.reading .heard .known{margin:0}`,
  which `book.css`'s later `.reading .known` used to win. Every future move must check the same:
  each `book.css` rule after the moved one that matches the same elements.
- **Worse:** the component stylesheets' order among themselves follows the import graph, not a
  written order, so no rule in one may lean on its order against another's.
- **Worse:** one spread's look can now span two files, the prototype's rules in `book.css` and the
  client's in its own file (the Crew spread's member page does), and the selectors stay global, so
  a rule in `crew.css` still matches wherever its class appears. Class names remain unchecked
  against the stylesheets (ADR-0024).
- Until the follow-up moves the rest, `book.css` still holds client-only sections beside the
  prototype port, so the rule holds only for the three spreads moved so far and for new ones.
- Revisit if a spread is ever loaded lazily: its stylesheet would then arrive only when the spread
  first opens, in whatever order spreads open, and the order the cascade relies on above would have
  to be made explicit.

## Alternatives considered

- **Leave `book.css` whole** — at 1053 lines the last follow-up called the split due, its
  condition ("if it grows") met, and every batch adds rules beside blocks that are ever harder to
  find in one file.
- **Split all of `book.css` at once** — a larger diff, mixed with this batch's rewrites of the same
  blocks; moving only the three blocks the batch rewrote kept the move apart from the changes and
  left the rest to the follow-up's named task.
