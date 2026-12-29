---
id: ADR-0043
title: The Challenge's chosen rite and custom are drawn once in fixed slots, their words cut to a few lines above 860px
status: accepted
date: 2026-11-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0043 · The Challenge's chosen rite and custom are drawn once in fixed slots, their words cut to a few lines above 860px

## Context

ADR-0026 settled that long reference text is drawn twice, whole and as a Read chip, and that the
book's container query shows one form. It listed the Challenge's chosen rite's and customs' words
among the entries that switch at 1100px: written out on paper slips across the right page above
1100px, and left out below, because with them the right page ran up to 140px past its foot at an
870px book. The slips appearing under the loadout also shrank the crew's figures, so choosing a
rite or custom moved the page.

On 2026-11-30 the owner asked for the rite and the custom as slots like the crew cards, filled
with the chosen piece and its details, with no list for them and no details below or apart from
the choices (`.plans/completed/2026-11-30_client-polish-batch.md`, item 2). The plan he approved put two half-width
slots side by side under the crew cards, at a fixed height, with the words inside on a wide book
and the cut-out and name only on a phone. Earlier rules still held: nothing on the page moves when
something is chosen, nothing scrolls, no text is under 13px, and nothing is shown on hover alone
(ADR-0028, ADR-0039). No person's data is involved.

## Decision

Each slot (`client/src/challenge/PrepCard.tsx`) draws the chosen piece's words once, inside the
slot, cut by a line clamp to four lines, or three on a book up to 1100px wide, and the slot's own
rule in `client/src/challenge/challenge.css` hides them on a compact book (860px and below), where
the slot shows the cut-out and name only. The words are not a `whole-only` / `compact-only` pair:
there is no chip form, and the whole words are reached through the chip's tip on hover and focus
(ADR-0039), the picker's line under its title on a press, and, while a threshold is told, the
Rites & Customs spread. Each part of a slot has a fixed height in its own type (the label one line,
the chip row as tall as the cut-out or a two-line name, the words their clamped lines), and an
empty slot keeps the words' room with an empty paragraph, so both slots stand the same height
whatever is chosen. This narrows ADR-0026: the Challenge's chosen rite and custom leave its list
of entries that switch at 1100px; the rest of it stands.

## Consequences

- Between 860px and 1100px the Challenge now shows the chosen words, cut to three lines, which
  ADR-0026 left out there; a phone still shows none on the page.
- Choosing, changing or clearing a rite or custom moves nothing: measured, the crew row, every
  card and figure, the slots and Set out keep the same boxes at 1440x900, 1280x720, a 960px and an
  870px book, and 844x390.
- **Worse:** the words are cut on every book. The whole text is never on the page; it is a hover,
  a focus or a press away.
- **Worse:** the slot's room is reckoned in `challenge.css` from the type of parts styled in
  `book/book.css` (the chip's two lines of 1.1 and its .88em of padding); a change to the chip's
  padding or line height there has to be checked against the slots by eye.
- Revisit if the owner wants a chosen piece's whole words on the page on a desktop, if a piece's
  name can run past two lines at the chip's width, or if the slots' place on the page changes.

## Alternatives considered

- **Keep ADR-0026's slips under the slots** (whole above 1100px, nothing below): against the
  owner's "no details below or separate from the choices", and the slips moved the page.
- **A slot that grows with its words:** each choice would move the page, against the owner's rule
  that choosing moves nothing.
- **Words in the slot only above 1100px, through `whole-only`:** leaves books from 860px to 1100px
  with none, where three cut lines fit.
- **The two slots stacked at full width:** taller, and the page's room would go from the crew's
  figures.
- **A slot height in book heights alone (`calc(var(--bh) * n)`):** the plan's first wording; at
  small books the 13px floor made the words taller than that share, and a line was cut through.
