---
id: ADR-0039
title: Loadout gift badges and the item show their details in a hover and focus tip; a press reaches the same words
status: accepted
date: 2026-11-29
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0039 · Loadout gift badges and the item show their details in a hover and focus tip; a press reaches the same words

## Context

ADR-0028 settled how a small pictured mark explains itself: its cue tag names it on hover and
keyboard focus, and pressing it opens a reading; "the book has no separate tooltip". It named its
own trigger for revisiting: a mark that needs hover content longer than a name. On 2026-11-29 the
owner asked, through the calling session, that on the Challenge's loadout cards the gift icons and
the selected item show their details on hover (the name, and the gift's words and cost or the
item's description), with tap and keyboard equivalents as ADR-0028 requires, and that hovering a
carrier's bust on the Items spread name them. The game is played on desktops and on phones held
sideways, where there is no hover, and iOS Safari does not focus a tapped button.

The book already had the cue tag (`.pick::after`, drawn from `data-cue`: one line of 13px sand
italic on umber) and one popover system, `usePicker`, whose reading and picker take focus and are
placed beside their anchor. A gift badge's press already opened its reading with the gift's
picture, words and cost. The item chip's press opens its Exchange picker, which showed the item's
name among its options but not its description. No person's data is involved.

## Decision

A pick may carry a tip: its details drawn inside its button as a hidden block, shown below it on
`:hover` and `:focus-visible` on the cue tag's umber paper, and given to a screen reader as the
button's description (`aria-describedby`; the block itself is `aria-hidden`). `Pick` and the
bare-icon picks take it as a `tip` prop (`client/src/book/controls.tsx`, with `TipWords` for its
name, words and cost); its styles are `.tip` in `client/src/book/book.css`, kept clear of the
book's edges by card position (the first card's tips run right from their pick, the last card's
run left). A gift badge's tip gives the gift's name, words and cost and replaces its cue tag; its
press still opens the reading. The loadout item chip keeps its *Exchange* cue tag above it and
shows its tip, the item's name and description, below it; its press opens the Exchange picker,
which now carries the held item's description under its title (`PickerSpec.about`), so that a tap
reaches the same words. A still placard (while a threshold is told) shows no tip, since no press
would reach its words. Every tip's words are reachable by a press, so the book still adds no
hover-only information. A carrier's bust over a written-out Items slip is a bare-icon pick of
ADR-0028's own kind: its cue tag names the carrier and its press opens their reading. This narrows
ADR-0028's "the book has no separate tooltip" to "no hover-only information and no second popover
component"; the rest of ADR-0028 stands.

The behaviour is the owner's request of 2026-11-29, relayed by the calling session; the mechanism
(a block the pick already renders, shown by CSS, rather than a script-placed popover, and the
Exchange picker's line as the item's press equivalent) is the agent's choice and waits for the
owner's word.

## Consequences

- A desktop player reads a gift's cost or an item's description by pointing at it, without a
  press; keyboard users see the same on focus, and a screen reader hears it as the control's
  description.
- No script: the tip is CSS on markup the pick renders, and it opens nothing, so it never competes
  with the page's one popover.
- **Worse:** the tip is placed by CSS alone, not kept on screen as the picker is. Its alignment by
  card position (first, middle, last) is a rule of thumb; a pick in a new place needs its own rule,
  or its tip may run past the book's edge.
- **Worse:** the same words are drawn twice for a gift (the tip, and the reading built on press)
  and for an item (the tip, and the Exchange picker's line), each written from the same catalogue
  fields, so a change to how one reads is made in two places.
- **Worse:** on a touch screen the tip is never seen; a phone player still taps for the details, as
  before.
- Revisit if tips are wanted on marks near other edges, where CSS placement runs out and the
  picker's placement code would earn its keep, or if players miss the details on a phone.

## Alternatives considered

- **A script-placed hover popover beside `usePicker`**, opened on pointer enter and keyboard focus
  and placed by `placePicker`. Kept on screen anywhere, but a second popover mode with its own
  open and close rules, which ADR-0028 rejected, and which three card positions do not need.
- **A longer cue tag** (`data-cue` holding the gift and its cost). One unwrapped line, and no way
  to set the name apart from the words.
- **Opening the reading on hover.** It moves focus and covers the card; a pointer passing over the
  row would open and close it.
- **The item's description in the Exchange picker's *Carries it* option** instead of a line under
  the title. The option is a choice, and it would carry reading text; it is also absent for a
  member who holds nothing.
