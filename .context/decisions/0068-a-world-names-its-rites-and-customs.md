---
id: ADR-0068
title: A world names its rites and customs once, and the judge's answer form is worded per world
status: accepted
date: 2026-12-30
deciders: ["claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0068 · A world names its rites and customs once, and the judge's answer form is worded per world

## Context

*Rite* and *custom* suit the desert and not a heist. The owner chose *warm-up* and *house rule* for The
Long Weekend and asked for the two to be each world's own throughout, prompts included. They stood in the
client's code, in the arbiter's and the grader's prompts, in the server's refusals and in the output
schema's field descriptions. The schema was one static class (ADR-0001), so every world was also sent
*the caravan* in two of its descriptions (ADR-0052).

Salt Caravan's prompt and schema must keep every byte, since the paid bake-offs were measured on them.

## Decision

- `setting.yaml` names both, one with its article and several: `rite`, `rites`, `custom`, `customs`. They
  default to those very words. The judge, the grader, the server's refusals and the client (`kinds` in
  `generated/client.json`) all read them from there.
- `book.yaml` may give the tab of the page with both a shorter label, `rites_and_customs`.
- `Episode`'s descriptions hold placeholders. `episode_form(words)` gives one subclass per world whose
  JSON schema has them written out, and that is what is sent. It is still static within a world.
- In code, file names, folders and ids the two stay rites and customs.

## Consequences

- No other world's judge reads *caravan*, *rite* or *custom* as a word any more, and Salt Caravan's
  prompt version is unchanged.
- **Worse:** picture ids such as `rite.own-up` still reach every judge.
- **Worse:** the sentences around the two words are the engine's: a rite is *performed* and customs are
  *sworn* in every world's prompt.
- **Worse:** each world is a schema of its own, which a provider prepares on its first call.
- The names are in the content hash, so changing one marks stored runs as rolled on other content; they
  play on.

## Alternatives considered

- **The names in `book.yaml`:** the judge is told nothing of that file (ADR-0060), so they would have been
  written twice.
- **A line in the heist's `guidance.md` telling the judge to say *warm-up*:** the prompt would still use
  the other words, and every author would have to think of it.
- **Neutral words in the schema for all worlds:** changes what Salt Caravan's judge is sent, which would
  need a paid bake-off.
