---
id: ADR-0048
title: A run is reached only by its random id, which the player's browser remembers
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0048 · A run is reached only by its random id, which the player's browser remembers

## Context

The first playable had one local player. `GET /api/runs/current` returned the newest open run, and
a new run was refused while one was open. On a public site every visitor would have shared one run.
The owner decided on 2026-12-28 that each browser has its own, with no accounts
(`.plans/completed/2026-12-28_host-on-free-render.md`).

## Decision

- **The id is the only key.** A run's id is a `uuid4`, 122 random bits. `/api/runs/current` and the
  rule of one open run are gone, and no route lists or finds runs.
- **The browser remembers one id**, in `localStorage` under `salt-caravan.run`
  (`client/src/api/ownRun.ts`). It is kept from the moment a run is shown, its end included, until
  the player begins again or the server says that the run is over for this browser: its own 404, or
  a run the player left. An error, or a page of the host's, never makes a browser forget its run.
- The id says nothing about who is playing, and the server stores nothing about them beside it.

## Consequences

- Any number of runs can be open at once, and a finished run shows its end and its History again
  after a reload.
- **Worse:** a player who clears the browser's storage, or changes browser, cannot get a run back,
  and nobody can look it up for them.
- **Worse:** whoever has the id can play the run. It stands in request paths, so it is in the
  host's request logs. That is accepted, since a run holds no personal data; revisit it when a run
  comes to hold any, or when accounts arrive.

## Alternatives considered

- **A cookie set by the server:** it would send an identifier with every request and need the
  site and the server to agree on cookie rules, for the same single value.
- **The run's id in the page's address:** easy to share by accident, and the hash already names
  the open spread.
