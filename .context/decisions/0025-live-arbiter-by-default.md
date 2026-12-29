---
id: ADR-0025
title: The live arbiter is the default everywhere, and a live server without an OpenAI key refuses to start
status: accepted
date: 2026-11-27
deciders: ["Odin Mühlenbein", "claude-code (AI)"]
context-repo: OdinMB/worlds-into-games
supersedes: ["ADR-0022"]
themes: [cost]
---

# ADR-0025 · The live arbiter is the default everywhere, and a live server without an OpenAI key refuses to start

## Context

ADR-0022 made `ARBITER` default to `rehearsal` outside production, so that a development server
spent nothing unless asked to. With milestone 4 the game became ready to playtest, and on
2026-11-27 the owner asked for the real experience, GPT-6 Luna on OpenAI, to be the default when
he starts the game locally, with the free rehearsal and Claude Haiku as alternatives.

A run's model spend was already capped (`RUN_SPEND_CAP_USD`, ten cents by default, about eleven
times an 8-threshold run on Luna). The tests and the simulation harness never relied on the
default: the tests hand the game its model directly, and the harness sets `ARBITER` itself to
`rehearsal` or `haiku`. A server on `live` without `OPENAI_API_KEY` used to start and then fail
every encounter with a missing-key error after its retries.

## Decision

`ARBITER` defaults to `live` in every environment; `rehearsal` and `haiku` run only when it names
them, and production still refuses both (the owner's decision). A server whose arbiter is `live`
and whose `OPENAI_API_KEY` is empty refuses to start, with a message that names the two
stand-ins, instead of failing each encounter (the agent's decision, so the new default cannot
fail quietly in a session without the key). The rest of ADR-0022 stands unchanged: what the two
stand-ins are, how Haiku runs, and where they plug in.

## Consequences

- Starting the game locally with a key in `server/.env` gives the real arbiter with no setting.
- **Worse:** a development server with a key now spends on every encounter unless told
  otherwise; the per-run spend cap is the only bound.
- **Worse:** a session without the key, such as a cloud session or an agent starting the dev
  server, must set `ARBITER=rehearsal` or `ARBITER=haiku`, or the server does not start.
- A production deploy without the key now fails at start rather than at the first encounter.
- Revisit if development spend shows up as more than a rounding error on the OpenAI bill, or if
  agents start servers often enough that the missing-key refusal gets in the way.

## Alternatives considered

- **Keep the rehearsal default** (ADR-0022) and set `ARBITER=live` in the local `server/.env`.
  The owner wanted the real experience without remembering a setting.
- **Default to `live` only when a key is present, otherwise fall back to `rehearsal`.** Quiet: a
  missing key would turn the game into placeholder stories without saying so.
- **Let a live server without a key start**, as before. Every encounter would fail after its
  retries, which reads as a broken game rather than a missing setting.
