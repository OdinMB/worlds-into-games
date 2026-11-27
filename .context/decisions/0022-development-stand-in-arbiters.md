---
id: ADR-0022
title: Two development stand-ins tell encounters without OpenAI spend, a keyless rehearsal and Claude Haiku through the Claude Code CLI; development defaults to the rehearsal and production refuses both
status: superseded
superseded-by: ADR-0025
date: 2026-11-27
deciders: ["claude-code (AI)"]
context-repo: narrative-rogue
themes: [cost, vendor]
---

# ADR-0022 · Development stand-ins for the arbiter: a keyless rehearsal and Claude Haiku through the Claude Code CLI

## Context

The first-playable plan (`.plans/2026-11-25_first-playable.md`) proposed this entry as one keyless
rehearsal arbiter behind `ARBITER=rehearsal`, defaulting to `live`. Before the game was built the
owner asked for two ways to develop in cloud sessions without spending API tokens: something static
when the responses do not matter, and Claude Haiku in the session's own environment when they do
(2026-11-25). Agents never load `server/.env`, and a cloud session has no OpenAI key; it does have
the Claude Code CLI, logged in.

## Decision

- **`ARBITER` names who tells encounters**: `live` (GPT-6 Luna on OpenAI), `rehearsal` or `haiku`.
  It defaults to `live` in production and to `rehearsal` anywhere else, so a development server
  spends nothing unless asked to. Production refuses the two stand-ins at load, and the setting is
  excluded from `render.yaml`.
- **`rehearsal`** is the bake-off's fake arbiter (`evals.fake_model`) with every turn allowed to end
  good, bad or with nothing, never grave, streamed in chunks of about 40 characters so the game's
  streaming path runs as it does live. Same seed, same episode.
- **`haiku`** runs `claude -p --model haiku --effort low` headless (no tools, no settings files, no
  saved session, the arbiter's own system prompt, the episode's JSON schema as `--json-schema`), as
  any LangChain chat model through `generate_structured`. It uses the machine's Claude Code login,
  is unstreamed, and is tracked under an unpriced model name, so its cost counts as zero: it is
  Claude account usage, not OpenAI spend. A CLI that fails, times out or reports an error is a
  transport error.
- **Where it plugs in**: `api.stand_ins.stand_in_for(settings.arbiter)` gives the game's caller the
  `model_for(encounter, seed)` the plan's telling takes, or None for `live`, where
  `resolve_encounter` builds Luna itself. The game's one import of `evals` is that module.

Haiku is not a backup model in ADR-0012's sense: it never runs in production, nothing falls back
to it, and its episodes measure nothing about the arbiter.

## Consequences

- Cloud sessions and the client can play whole roads with no key and no spend.
- **Worse:** a `haiku` episode took 52 s at low effort on the fixture dune (95 s at the CLI's
  default), against Luna low's p50 of 13.4 s; it is for reading prose, not for feeling the wait.
- **Worse:** the owner's local server now needs `ARBITER=live` in its `.env` to tell encounters with
  Luna.
- **Worse:** Haiku judges differently from Luna; a judgement problem seen under `haiku` must be
  confirmed live or in the bake-off before anything is changed for it.

## Alternatives considered

- **A file handoff to a Claude Code subagent** in the running session. It needs an agent in the
  loop for every encounter; the headless CLI is the same model without one, and an unattended
  command can drive it.
- **Defaulting to `live` everywhere**, as the plan proposed. A development server with a key in its
  environment would spend on every encounter by default.
