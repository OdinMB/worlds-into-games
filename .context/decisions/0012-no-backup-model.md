---
id: ADR-0012
title: The engine runs every tier on one provider and keeps no backup model on another
status: accepted
date: 2026-11-24
deciders: ["claude-code (AI)"]
context-repo: worlds-into-games
themes: [vendor, cost]
---

# ADR-0012 · The engine runs every tier on one provider and keeps no backup model on another

## Context

ADR-0002 made the arbiter one call per encounter with no fallback inside `resolve_encounter`, and
left routing a refusal to a backup model to the game's future API caller, which would call again
with `backup=True`. The engine carried that path: `engine/llm.py` had a backup tier on Anthropic
(Claude Haiku 5.5), `settings.py` read `ANTHROPIC_API_KEY`, `server/env.example` and `render.yaml`
named the key, the bake-off had three haiku arms with their reasoning-token assumptions and a
verified price, and `langchain-anthropic` was a runtime dependency.

The owner then decided ("When the judge fails", `concept/decisions.md`, 2026-11-24): no backup
model from another provider; a transport error, timeout or unusable reply is retried on the same
model; an episode with invalid details keeps its result unless a dropped detail changed a gain or
loss. His "Arbiter model" entry says other providers stay possible but are not defaults, and none
is a fallback. The decision is his; this entry records how the engine carries it out, the
agent's reading, which the coordinator of round 4 settled.

## Decision

- **No backup path.** `engine.llm`, `resolve_encounter`, the runner and the bake-off's arms take
  no `backup` flag; every tier is built from `MODEL_CONFIG` alone. The Anthropic build, the key
  setting and its template and blueprint entries, the haiku arms, their reasoning assumptions and
  the Haiku price are gone, and `langchain-anthropic` leaves the dependencies.
- **Provider-agnostic where it costs nothing.** `Provider` stays an enum, and `_effort_kwargs` and
  `get_chat_model` dispatch on it, so another provider is a member and a branch.
  `generate_structured` still takes any injected LangChain chat model and reads only LangChain's
  normalized stop reasons and usage, the cache-write split by lifetime included. The episode
  schema keeps inside the tighter union limit Anthropic sets, which a test still checks.
- **Retrying on the same model**, and keeping an episode whose dropped details changed no gain or
  loss, belong to the game's encounter API, which is not built yet.

This narrows ADR-0002: its one call per encounter, with failures raised as `ArbiterFailure`,
holds; its routing of a refusal to a backup model no longer applies. It does not supersede it.

## Consequences

- One key to hold and one provider's terms to watch; the runtime lock loses three packages
  (`langchain-anthropic`, `anthropic`, `docstring-parser`).
- Every bake-off arm runs on OpenAI, so a default run and a named one need the same key.
- **Worse:** an OpenAI outage or a refusal has no fallback; the game can only retry or fail the
  encounter.
- **Worse:** adding another provider later means adding back its build branch, key setting,
  template and blueprint entries, price, reasoning assumptions and dependency.
- **Worse:** run folders from before this entry name haiku arms and a `backup` field in their
  `meta.json`; they still score (arms the registry no longer has are listed after the rest), but
  cannot be rerun.
- **Revisit** if OpenAI's terms, price or availability change, or if the owner names another
  provider as an option.

## Alternatives considered

- **Keeping the Anthropic build without a backup role**, as a provider option. It keeps a key,
  a setting and a dependency for a path nobody calls; "possible" costs only a branch to add later.
- **Keeping `langchain-anthropic` as a development dependency** for its schema and wire tests.
  It would test an integration nothing uses; the schema limit is checked without it.
- **Leaving the backup path dormant until the encounter API is built.** The owner has decided it
  will not be used, and a dormant path invites a future caller to route failures to it.
