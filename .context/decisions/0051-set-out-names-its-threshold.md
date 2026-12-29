---
id: ADR-0051
title: Set out names the threshold the page shows, and the server refuses it when the run has gone on
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [cost]
---

# ADR-0051 · Set out names the threshold the page shows, and the server refuses it when the run has gone on

## Context

The client never sends an action twice by itself (ADR-0050), but the player can press again. A page
that never heard its Set out was taken still shows the old threshold, and so does a second tab after
the first one played on. The server checked only that the run was open and not being told, so it
took such a loadout for the next threshold: told, and paid for, where the player had seen neither
the challenge nor what was at stake.

## Decision

- `POST /api/runs/{id}/set-out` requires `?position=`, the threshold the page shows. The server
  answers 409 when the run stands before another one, and the client then reads the run again and
  shows it as it stands.
- It is a query parameter, not a field of the loadout, because the loadout is kept in the run's
  history, and a run saved before this would no longer match its shape.

## Consequences

- Pressing Set out again is safe on any page, however old.
- **Worse:** every caller of the route, the simulation harness included, has to say where it thinks
  the run stands.
- **Worse:** exchanges and resting-place actions have no such check. They cost nothing and answer
  with the run as it now stands; revisit this if one of them comes to cost a model call.

## Alternatives considered

- **A key per Set out that the server remembers:** more to store, and it does not catch a second
  tab.
- **A version number on the whole run:** would also refuse a Set out after a harmless exchange in
  another tab.
