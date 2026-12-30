---
id: ADR-0070
title: Only the 200 telling feeds that closed last are kept for a page that reloads
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [cost]
---

# ADR-0070 · Only the 200 telling feeds that closed last are kept for a page that reloads

## Context

ADR-0019 keeps each run's latest feed, a whole told story in memory, until that run's next Set out. A run
that ends or is left has no next Set out, so its feed stayed until the server restarted, and the number of
them grew with every visitor. A page needs a closed feed only when it reloads shortly after its story
ended. Where the server answers 404 instead, the client reads the run again, as it already does after a
restart.

## Decision

A feed that closes becomes the newest of the closed ones, and closed feeds beyond the newest 200
(`KEPT_FEEDS` in `api/tellings.py`), over all runs, are dropped. A feed whose story is still being told is
never dropped, however many there are.

This narrows one point of ADR-0019, which otherwise stands: its "kept until the run's next Set out".

## Consequences

- The memory closed stories take is bounded, whatever the number of runs.
- **Worse:** a page that reloads after 200 newer stories have ended shows the run after its story, not the
  story told again. The crossing can still be read again from the History.
- The bound is a count, not a size or an age. Revisit it if stories grow much longer, or if the server
  runs short of memory.

## Alternatives considered

- **Dropping a feed as soon as it closes:** a reload in the last second of a story would lose its end,
  which ADR-0019's replay is there to prevent.
- **Dropping by age:** it needs a clock and something that runs on it, and bounds nothing on a busy hour.
- **Leaving it to restarts:** a deploy clears the memory, but nothing says how often one comes.
