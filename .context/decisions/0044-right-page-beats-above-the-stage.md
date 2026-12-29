---
id: ADR-0044
title: A step's right page stacks its overflow beats above the stage, and the step's ending in a fixed room right under it
status: accepted
date: 2026-11-30
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [accessibility]
---

# ADR-0044 · A step's right page stacks its overflow beats above the stage, and the step's ending in a fixed room right under it

## Context

ADR-0042 packed a step's beats into fixed top-anchored columns: the left page's, then the right
page's under the challenge's stage, which took the top half of that page, with the step's
consequence (or the quiet slip of a step that ended with none) lying in room kept for it under the
stage or under the right page's last beat. On 2026-11-30 the owner asked that beats continuing
onto the right page come first, then the encounter image, with the step's result always attached
below the image (`.plans/completed/2026-11-30_encounter-reading-polish.md`). Under ADR-0042 a
right-page beat sat between the image and the consequence, splitting them.

A desktop's right page held about one long beat beside the stage and the ending's room, and a
phone's none (measured at 1440x900, 1280x720 and 844x390 with beats of the arbiter's length). The
step counter's three ribbons hang from just under the right page's top by the fold (the owner's
pick of 2026-11-29). ADR-0042's promise that nothing shown moves had to hold through the change,
and the same plan made every state of the step's foot a larger ticket, which took a little more of
the page.

## Decision

The right page of a step's leaf draws, top to bottom: the ribbons; its column of beats,
top-anchored and measured as before, its whole inner height now its room for beats; the stage at
its fixed height (half the page); and a room of fixed height for the step's ending (`.cq-slot`,
`--cqroom` in `client/src/episode/episode.css`, about a two-line consequence card, and 16px more on
a compact book, whose right page holds no beat) right under the stage, where the consequence or the
quiet slip lies on the step's last leaf once shown, touching the stage as before, and which stays
empty otherwise. Every leaf of every step draws all four, whether or not a beat reaches its right
page, so the stage and the ending's room keep one place on every step spread. The column holds
beats only (`client/src/episode/BeatColumn.tsx`), and its room is no longer reduced by the
ending's, which is now outside it. The packing rule (`client/src/episode/pack.ts`) is unchanged.
This narrows ADR-0042's order of the right page and where the ending lies; the rest of ADR-0042
holds.

The plan that Odin Mühlenbein approved on 2026-11-30 stated this choice; the code carries it out.

## Consequences

- A step's result always lies on its image, as the owner asked, and a beat on the right page reads
  before the image, in reading order.
- Nothing shown moves: the beats column grows downward from the top, and the stage and the
  ending's room never move within a step or between steps. A five-beat step of long beats still
  fits one desktop spread (four on the left, one on the right) and takes three leaves on a phone.
- **Worse:** a spread whose right page holds no beat shows open paper above the image; the image
  no longer sits at the top of the page there, as it did.
- **Worse:** the right column's top is where the step counter's ribbons hang, so a beat there lies
  over them where they meet: the short ribbons show whole above it, and the long one, the step
  being read, shows its colour above the beat and passes behind it.
- **Worse:** the ending's room is still a fixed length; a consequence longer than about three
  lines runs into the space below it, toward the foot, as under ADR-0042.
- Revisit if the right page should hold more than about one beat on a desktop, or if the stage's
  share of the page or the foot's height changes, since they decide whether a right-page beat fits
  at all.

## Alternatives considered

- **Bottom-anchoring the right column, so its beats sit on the image.** A second beat there would
  push the first up, breaking ADR-0042's rule that nothing shown moves.
- **The image at the top until a beat lands on the right page.** The image would jump down
  mid-step, the move the owner's request was about.
- **Starting the column below the long ribbon.** It hangs about thirteen of the page's hundred
  height units; a desktop's right column would then hold no long beat, and a five-beat step would
  take two spreads.
- **Keeping ADR-0042's order.** What the owner asked to change.
