---
id: ADR-0003
title: Game content is YAML inside the package, one global id space, validated at load
status: accepted
date: 2026-11-23
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [handover]
---

# ADR-0003 · Game content is YAML inside the package, one global id space, validated at load

## Context

All game content is written before release and fixed at ship. Loadouts, episodes and eval cases
all refer to it by id. The arbiter cites pieces by their bare id, so two pieces of different kinds
sharing an id would be ambiguous. YAML was already a dependency, and it reads as prose for the
long "why" lines.

## Decision

Content lives as YAML under `server/src/narrative_rogue/content/data/<setting>/`: one file per
challenge, and a fixed set of shared files for the other kinds (`consequences.yaml` holds both
the consequence kinds and the generic wound cards). `load_content` reads it into strict, frozen
Pydantic models that reject unknown fields.

- **One id space.** Every id is kebab-case and unique across all kinds: challenges, variants,
  clues, rumours, hooks, vignettes, crew, traits, scars, items, rites, customs, stances,
  conditions, consequence kinds, wound cards and mood plates.
- **Pictures** have their own namespace, unique among pictures.
- **Checked at load.** Every cross-reference is checked when the content loads. Every problem is
  collected, with its file and its path inside the file, and they are raised together as one
  `ContentError`.

## Consequences

- A cited id is never ambiguous.
- A broken setting fails at load with a full list of problems, never mid-run.
- **Worse:** ids must be unique across the whole setting, so inner ids carry their challenge's id
  as a prefix by convention. The ids are long.
- **Worse:** the setting ships inside the package, so any content change is a deploy.
- **Revisit** when content becomes a generated build artifact, or when a second setting has to
  share the id space.

## Alternatives considered

- **Python modules or JSON.** Python would mix content with code. JSON reads badly for long prose
  lines.
- **A separate id space per kind.** The arbiter cites pieces by bare id, so a clash between kinds
  would be ambiguous.
