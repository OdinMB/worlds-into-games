---
id: ADR-0017
title: The run engine is its own package, run/, and uses only the arbiter package's exports
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0017 · The run engine is its own package, run/, and uses only the arbiter package's exports

## Context

The first playable needs run state, rolling a road, turning a Set out into an encounter, the
owner's retry rule and applying an encounter's outcome. These change for their own reasons: the
arbiter is a pure "one encounter in, one resolution out" unit, and `api/` is HTTP.

## Decision

- **`narrative_rogue.run`** holds the run engine: `state` (the run and its records), `roll`
  (rolling a new run), `threshold` (a Set out to the arbiter's `EncounterSetup`), `aftermath`
  (applying a `Resolution`, ending the run), `telling` (the retry rule) and `store` (runs on
  disk).
- **The arbiter stays run-agnostic**, and `run/` and `api/` import only what
  `narrative_rogue.arbiter` exports (`arbiter/__init__.py`), never its modules' internals.
  `server/tests/test_run_import_boundary.py` holds this over every module of both packages.
- **`api/` routes, projects and holds the running tellings**: `runs.py` (routes), `views.py`
  (what the player may see, ADR-0021), `tellings.py` and `feed.py` (ADR-0019).

## Consequences

- The arbiter can be reshaped behind its exports (the enforce split of the plan's step 2) without
  touching the run engine.
- The exports grew by what the run and the API use: the setup's parts, `hook_subjects`,
  `Encounter`, `AppliedConsequence`, `INVENTIONS` and the shown parts of an episode.
- **Worse:** a new need of `run/` from the arbiter is one more export, a small cost each time.

## Alternatives considered

- **Growing `api/` into the game:** an HTTP module holding game rules.
- **Putting the run in `arbiter/`:** the arbiter would learn about roads and camps.
