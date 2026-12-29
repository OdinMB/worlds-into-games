---
id: ADR-0001
title: The episode schema is static; encounter ids are checked and repaired by the server
status: accepted
date: 2026-11-23
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: worlds-into-games
themes: [ai-risk]
---

# ADR-0001 · The episode schema is static; encounter ids are checked and repaired by the server

## Context

The arbiter's episode may only use this encounter's actors, committed pieces, wound cards and
pictures. Both providers bind structured output to a JSON Schema. Anthropic compiles each new
schema before first use and caches the compiled grammar for 24 hours from its last use. OpenAI
also notes added latency on the first request with a new schema.

The schema also had to fit both providers' limits:

- OpenAI's strict mode requires every field to be required.
- Anthropic allows at most 24 optional and 16 union-typed parameters per request, and supports
  no `maxItems`.

Players never type, so the bake-off cannot run an injection probe. It needed another way to
measure whether a model stays inside an encounter.

## Decision

We bind one fixed `Episode` schema (`server/src/narrative_rogue/arbiter/episode.py`) for every
encounter:

- ids are plain strings;
- grades and piece effects are enums;
- every field is required, and only a few may be null;
- no list count is constrained.

After parsing, `arbiter/enforce.py` checks every id and count against the assembled encounter.
It repairs or drops whatever does not fit and records each change as a correction:

- a beat whose actor is unknown is dropped;
- a picture not on the menu falls back to the actor's portrait or the main plate;
- beats, pictures and lines beyond their counts are trimmed.

Harm is out of scope here; ADR-0002's clamp handles it.

## Consequences

- The schema is compiled once and stays cached.
- Invented ids become measurable: the bake-off's gate 5 counts `invented_reference` and
  `invented_liability` corrections.
- **Worse:** a model can still emit an id that is not in the encounter. Every consumer of an
  episode must therefore take it through `enforce`, never the raw parse.
- **Worse:** the schema's field descriptions are prompt text sent on every call. Rewording one
  changes `PROMPT_VERSION`, and results from different versions are not pooled.
- **Revisit** if the chosen arm invents references often enough that the repairs visibly damage
  episodes, or if a provider offers per-request enums without a compile cost.

## Alternatives considered

- **A schema built per encounter, with enum ids.** It makes invented ids impossible. But every
  encounter would then need a newly compiled schema, which adds latency and defeats schema caching.
  The bake-off could also no longer measure whether a model stays inside the encounter.
- **Strict counts in the schema.** A count violation would fail the parse before `enforce` could
  repair an episode that is otherwise good (a plan review finding).
