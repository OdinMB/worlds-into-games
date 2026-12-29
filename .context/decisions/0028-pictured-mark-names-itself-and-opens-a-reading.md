---
id: ADR-0028
title: A small pictured mark names itself in the cue tag and opens a reading on press; the book has no separate tooltip
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0028 · A small pictured mark names itself in the cue tag and opens a reading on press; the book has no separate tooltip

## Context

The owner asked for a picture of every crew gift, shown small on the member's figure on a
loadout card, with a tooltip giving the gift (its name, what it gives, what it costs) that works by
tap and by keyboard (`.plans/completed/2026-11-28_gift-pictures-favicon-and-status-icons.md`;
`concept/decisions.md`, "Book structure, the Crew spread and the reference pages"). The game is
played on desktops and on phones held sideways, where there is no hover.

The book already had one popover system: `usePicker` in `client/src/book/usePicker.tsx`, whose
reading (`client/src/book/Reading.tsx`) is placed beside its anchor and kept on screen, takes focus
inside, closes on Escape and returns focus, and opens while a threshold is told because it changes
nothing. Every pick also carries a hover and focus cue tag, an umber chip in 13px sand italic drawn
from its `data-cue` (`book.css`, `.pick::after`). iOS Safari does not focus a tapped button, so a
tooltip shown on `:focus-visible` does not appear on a tap there, and a gift's three lines at 13px
near a page edge need the placement the reading already has.

## Decision

A gift's picture on a loadout card is a bare-icon pick, `GiftBadge` in
`client/src/book/controls.tsx`, built on `PickButton` as the Exchange icon is. Its cue is the
gift's name, so hover and keyboard focus show the name in the cue tag (drawn below the badge,
since the badges sit at the top of the card and *Choose who*'s cue is drawn above it); its
accessible name is *<gift>: gift of <member>*. Pressing it (click, tap, Enter, Space) opens the
page's reading with the gift's picture, name, words and cost (`EntryReading` in
`client/src/crew/EntryReading.tsx`), and pressing again or Escape closes it. It is never busy. The
book adds no hover-only or CSS tooltip and no second popover component; a small pictured mark that
needs explaining names itself in the cue tag and opens a reading.

The plan that Odin Mühlenbein approved on 2026-11-28 stated this choice; the code carries it out.

## Consequences

- One popover system: the gift's reading behaves as every other reading (placement, focus,
  Escape, open while a threshold is told), with no new component to keep in step.
- Tap, click and keyboard all reach the whole gift; a screen reader hears its name and whose it is.
- `PickProps.cue` now means either what pressing does or, on a bare icon, what it holds.
- **Worse:** hover alone shows only the name, not the gift and cost; reading those takes a press,
  which on a desktop is one more step than a rich hover card.
- **Worse:** a pick's cue tag was always a verb (*Choose who*, *Read*); on a gift badge it is a
  noun, a second meaning the style kit now has to say.
- Revisit if players miss what a gift does without pressing it, or if a mark needs hover content
  longer than a name.

## Alternatives considered

- **A CSS tooltip on `:hover` and `:focus-visible`.** No JavaScript, but a tap on iOS Safari shows
  nothing, and three lines near a page edge need placement it cannot do.
- **A new `Tooltip` component with a hover delay.** A second popover system beside `usePicker`,
  while the Crew spread's readings already carry this content.
