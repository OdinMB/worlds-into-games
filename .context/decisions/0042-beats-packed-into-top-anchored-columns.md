---
id: ADR-0042
title: A step's beats are packed into fixed top-anchored columns from measured heights
status: accepted
date: 2026-11-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0042 · A step's beats are packed into fixed top-anchored columns from measured heights

## Context

The owner asked on 2026-11-29 that a step's beats appear one at a time "where they belong, one
after the other", which meant knowing each beat's place on its page before it shows
(`.plans/completed/2026-11-30_tap-to-reveal-beats.md`). The left page's column spaced its beats
evenly (`justify-content: space-evenly`, then auto margins in `client/src/book/book.css`), so a new
beat moved the ones above it, and past three or so it scrolled. A beat's height is its picture
(17bh) or its placard, whichever is taller, and the placard's height depends on its line's length,
which the arbiter writes and the stream delivers over seconds; the arbiter may write up to five
beats a step (`MAX_BEATS_PER_TURN`).

Reckoned from the stylesheet and confirmed in Chromium: at 1440x900 (a 1306px book, 653x816
pages) the left page's column holds four long beats and the right page, under the stage that takes
half of it, one more above room for the step's consequence, so a five-beat step fits one spread; at
1280x720 the same; on a phone held sideways (844x390, a 722px book, 361x344 pages) the left column
holds two and the right page only the stage and the consequence, so a five-beat step takes three
spreads. The owner chose that a step too long for its spread continues on the next spread rather
than scroll, and that no page scrolls, scrolling staying only as a safety net.

## Decision

Both columns stack their beats from the top with a fixed gap, so a beat added under the last never
moves the ones above. On a live page (never a still page or a turning leaf's copy), the left
column (`client/src/episode/BeatColumn.tsx`) draws every arrived beat of the telling in a probe at
the column's width: absolutely positioned at no height, `visibility: hidden`, `aria-hidden` and
`inert`. Read before paint on every render and again on any resize, it reports each beat's height
(rounded up), the column's height on the leaf it draws, the swing to the other kind of leaf (a
continuation leaf trades the title cartouche for a foot holding *Earlier*; both drawn in the probe
to be measured), and the gap; the right column reports its room under the stage less the room
kept for the step's ending (`--cqroom` in `client/src/episode/episode.css`, measured through a
sizer). Each step's foot always holds a ticket's height, so the room does not change as the cue
changes. `client/src/episode/measures.ts` keeps each kind of leaf's own measure over one inferred
from the other by the swing, so the leaf on show never changes the room of the other kind once
that was measured (a page the probe does not copy exactly, as step 1 with its *begins again* line
after a retold telling, would otherwise move a shown beat between leaves).

`pack` (`client/src/episode/pack.ts`) gives each measured beat a slot in reading order: leaf 1
left, leaf 1 right, leaf 2 left, and so on. A beat goes in the current slot if it fits, else the
next; an empty left slot takes any beat, even one too tall for it (that column then scrolls); a
right slot takes a beat only if it fits. Packing stops at the first beat not yet measured, which
the reader counts as not yet arrived (ADR-0041), so no beat shows before its place is known. Greedy
packing is prefix-stable: a beat arriving later never moves one placed before it. The step's
ending lies on the right page of its last leaf, under the stage or that page's last beat, in the
room kept for it. Measures are kept per episode and step above the page turn, and a step not yet
measured borrows the last room measured, so the incoming page of a turn draws with the heights its
beats had when they arrived.

The plan that Odin Mühlenbein approved on 2026-11-30 stated this choice; the code carries it out.

## Consequences

- No shown beat moves while the reader reads, and no page scrolls in practice; a phone gets every
  beat at full size on its own spreads.
- One packing serves every layout, a phone in portrait included (it gets the same packing on its
  small book), with no per-layout table to keep.
- **Worse:** a resize or a late webfont repacks everything, which may move beats once; and a step
  whose own columns are not measured yet borrows another's room until its page is live, so it may
  repack once when it is turned to (after a resize, or where its title wraps differently). The room
  of a continuation leaf not yet seen is inferred, and comes out too small after a retold telling
  (the *begins again* line is not in the probe), which only leaves room unused.
- **Worse:** every arrived beat is drawn twice on a live left page (the probe and the column), and
  each render reads their heights, which forces a layout.
- **Worse:** the room kept for the ending is a fixed length (about a two-line consequence card); a
  longer card runs into the space below, which is room for the foot.
- Revisit if the arbiter's beats grow past what a column holds, or if beats gain parts whose
  height changes after they show (pictures that load in at their own size would break the rule
  that a beat's height is known before it shows).

## Alternatives considered

- **Hidden placeholders measured in the flow as they arrive.** They cannot place a beat on a leaf
  not on screen, which a phone needs constantly.
- **A fixed number of beat slots per layout in CSS.** A beat's height varies with its line's length.
- **Shrinking the pictures to fit every beat.** The count is unknown while the stream runs, so
  earlier beats would reflow.
- **Keeping the scroll.** What the owner asked to end.
