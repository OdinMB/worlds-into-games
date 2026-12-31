---
id: ADR-0072
title: The wait before a telling is a state of the reader, left only by the player
status: accepted
date: 2026-12-31
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0072 · The wait before a telling is a state of the reader, left only by the player

## Context

Step 1's spread showed the wait until the telling's first beat arrived, and then turned into the step by itself,
often while the player was still reading the passage written for the wait. The owner decided that nothing skips
to the encounter by itself: *Go on* becomes available, marked so that nobody misses it. How the reader holds
that was left open.

The reader's place is client state held above the page turn (ADR-0041), and the step pages draw from its
snapshot (ADR-0045). Whether the wait was on show was read from the telling's status alone.

## Decision

- The reader holds whether the live telling's wait has been left, and its snapshot says `waits` until then. On
  the wait it gathers nothing else: no beat is shown or announced, in either reading pace.
- *Go on* is offered once there is something behind it: the first beat, or that the telling came to nothing.
  Leaving is the reader's own *advance*, so a click, a tap, Space and Enter all do it.
- The wait belongs to one telling: a retold one brings it back. A later step on show counts as having left it.
- The wait stays on step 1's address. A reload before a later step is open therefore shows the wait again, one
  press from the story.

## Consequences

- A slow reader finishes the passage, and the telling goes on arriving behind it, so more of it is ready.
- One more press per encounter, also under *All at once*.
- **Worse:** the time from *Set out* to the first beat a player reads now includes the player; the 15 seconds in
  `concept/decisions.md` hold until *Go on* is ready.

## Alternatives considered

- **An address of its own for the wait:** a reload would know whether it was left, but it adds a page to the
  book's order, to the history and to every rule on which step may open.
- **Moving on by itself after a pause:** shorter for whoever looks away, and still the skip the owner objected to.
- **Leaving the wait out under *All at once*:** that setting is about the beats, and the skip would be back.
