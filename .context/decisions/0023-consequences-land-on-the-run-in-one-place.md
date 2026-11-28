---
id: ADR-0023
title: Every consequence lands on the run in one place, the aftermath, and the night's four effects open the next night, which the night's rules read instead of the record
status: superseded
superseded-by: ADR-0029
date: 2026-11-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [ai-risk]
---

# ADR-0023 · Consequences land on the run in one place; the night reads the night, not the record

## Context

The first-playable plan (`.plans/completed/2026-11-25_first-playable.md`, "Debt named") found each
consequence effect's handling spread over `Encounter.targets_for`, the prompt's `_falls_on`,
`PickStanding`, `inventory.items_gone` and `run/aftermath.py`, and wanted a refactor giving each
effect one place before milestone 2, whose night would be "the second run-side reader of the scout,
job and Tend effects". Its milestone sketch had the night read the last threshold's record.
Reaching `_falls_on` changes the arbiter's prompt, which would void the bake-off.

## Decision

- **`run/aftermath.py`'s `apply_resolution` is the one place in the run where every effect lands.**
  Its exhaustive `match` over `Effect` now also gathers `scout`, `camp-job-gained`,
  `camp-job-lost` and `tend-waived`, and opens the next `Night` with the net job change, the Tend
  waivers and the parts a free scout turns face-up (drawn from the run's seed, without repeats).
- **The night's rules (`run/night.py`) read that `Night`, never an effect or a record.** A new
  effect still fails the type check in exactly one run-side place.
- **The night before a threshold moves into its record at the aftermath**, so the record keeps
  which parts were face-up, which clues were heard and which jobs were worked, and the History
  list shows them without anything stored twice. Weary is derived from the night's jobs and no
  longer stored on a crew member.
- **The arbiter-side spread stays as it is.** Milestone 2 adds no in-encounter reader, and the
  prompt and the bake-off are untouched.

Confirmed by Odin Mühlenbein on 2026-11-26 with the milestone 2 plan
(`.plans/completed/2026-11-26_first-playable-m2.md`).

## Consequences

- A carried job change and a waiver hold for the next night only. An untold threshold keeps its
  night's jobs, clue and face-up parts for the next Set out, but closes it: Set out ended the
  night, so it takes no more jobs or asks (exchange stays free).
- **Worse:** runs saved before milestone 2 no longer load (their crew carry `weary` and they lack
  `night`); there were only local development files.
- **Worse:** the arbiter-side handling of each effect is still spread over four places; the -pm
  backlog item "Each consequence effect is handled in one place" keeps only that part.

## Alternatives considered

- **The whole refactor first.** It reaches the prompt's `_falls_on` for a seam milestone 2 does
  not touch, and would void the bake-off.
- **The night reads the last record's consequences**, as the milestone 1 sketch said. That is the
  second run-side reader the debt warned about, with effect names in two run modules.
