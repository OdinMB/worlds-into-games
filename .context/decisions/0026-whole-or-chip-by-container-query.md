---
id: ADR-0026
title: Entries whole on a wide book and Read chips on a narrower one are both drawn and switched by the book's container query
status: accepted
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [accessibility]
---

# ADR-0026 · Entries whole on a wide book and Read chips on a narrower one are both drawn and switched by the book's container query

## Context

The book redesign (`.plans/completed/2026-11-28_book-redesign.md`) moved reference text out of chips where
there is room: the owner asked for a crew member's gifts and carried item, and every item, rite
and custom, written out in full on a desktop, while on a phone each stays a chip with its picture
and name that opens the text in a reading ("desktop full, phone taps"; `concept/decisions.md`,
"Book structure"). No page may scroll but a step's beats, and no text may be under 13px.

The book's compact layout was already pure CSS: one `@container book (max-width: 860px)` query
in `client/src/book/book.css` (ADR-0024) reshapes nearly every block at once, and nothing in the
client measures the book's width. A chip is a button that opens a popover and takes focus; the
written-out form is plain text.

When the whole forms were measured by eye between the compact layout's 860px and a full desktop
book, the 13px floor made Items (by up to about 230px at an 880px book), Rites & Customs, a
scarred member's crew page and the Challenge's right page with a rite and customs chosen (by up
to 140px at 870) taller than their pages, Items until the book is about 1100px wide, which a
1280x720 window does not reach.

## Decision

Each such entry is rendered in both forms, the whole one marked `whole-only` and the chip marked
`compact-only`, and the book's own container query hides one with `display: none`. No script
measures the book. Most pages switch with the compact layout: the whole form above 860px, the
chip at 860px and below. Items, Rites & Customs, a crew member's page and the Challenge's chosen
rite and customs switch at 1100px instead. `client/src/book/Article.tsx` draws an Items or Rites
& Customs entry both ways; the crew page draws its marks and its item's description both ways;
the Challenge spread uses `whole-only` alone for what it leaves out on a compact book (the
watch's lanterns, the jobs' lines, the clue lines) and, up to 1100px, the chosen rite's and
customs' words.

The plan that Odin Mühlenbein approved on 2026-11-28 set the switch at the compact layout's
860px for every page. The 1100px width for the long entries, from the measurements above, was
the agent's choice during implementation; it waits for the owner's word in the build's
follow-up.

## Consequences

- The whole and chip forms stay in step without code: both read the same catalogue and run, and
  `display: none` takes the hidden one out of the accessibility tree, so a screen reader meets
  one form.
- The book now has two widths that matter, 860px for the compact layout and 1100px for the long
  entries; between them Items, Rites & Customs and a crew page show the full layout with chips,
  and the Challenge leaves the chosen rite's and customs' words out, which neither the prototype
  nor the plan drew.
- **Worse:** the entries concerned are in the DOM twice, and a change to how one is shown is
  made in two places in the markup (the whole block and the chip's reading), which only the eye
  check catches.
- **Worse:** jsdom has no container queries, so no unit test can say which form shows; the
  844x390, mid-width and 1440x900 checks in `.context/development.md` are the guard.
- Revisit if a third form appears, if the entries drawn twice grow to long lists, or if the
  type floor or the page's room changes enough that the 1100px width no longer matches where the
  whole forms fit.

## Alternatives considered

- **A JavaScript hook measuring the book's width.** A second copy of the threshold outside the
  stylesheet, a first render in the wrong form until it measures, and a new mechanism where the
  compact layout is CSS everywhere else.
- **One markup restyled by CSS.** A chip that opens a popover on a phone but is plain text on a
  desktop changes its role and focus behaviour, which CSS cannot do.
- **The switch at the compact layout's 860px everywhere, as planned.** Simpler, one width only,
  but Items, Rites & Customs and a scarred member's page spill off their pages on desktop books
  between 860px and about 1000–1100px wide.
- **1100px everywhere.** Also simple, but it hides the Challenge's lanterns, job lines and clue
  lines on common laptop windows (a book about 1050px wide) where they fit.
