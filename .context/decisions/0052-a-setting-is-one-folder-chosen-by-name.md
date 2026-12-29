---
id: ADR-0052
title: A setting is one folder chosen by name, and its texts go into fixed places of the engine's prompt
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [handover]
---

# ADR-0052 · A setting is one folder chosen by name, and its texts go into fixed places of the engine's prompt

## Context

The owner wants the engine and the world's data apart, so that a setting can be shown, and another
one written, as a folder of files. The world's laws, part of the judging rules, the worked example,
the words for carried things and some desert wording were in Python. At the same time the rules that
state what the server enforces must stay in the prompt whatever the world, and Salt Caravan's prompt
must keep every byte, since the paid bake-offs were measured on it.

## Decision

- Beside the YAML files of its people, places and things, a setting's folder holds `world.md` (how
  the world works), `guidance.md` (four sections under fixed headings: who the player is, how the
  world judges, what the crew have, how the story sounds), `setting.yaml` (the words the engine's own
  sentences need) and, if it has one, `example.yaml` (one encounter told well).
- The engine keeps the prompt's order and every rule that says what the server enforces or how the
  output fits together, in `arbiter/prompt.py`, and puts the setting's texts into fixed places among
  them.
- `SETTING` names a folder under `content/data/`. The server refuses to start on a setting that is
  broken or too small for a run, and lists everything that is wrong at once.
- The sizes of a run (five crew, eight thresholds, three turns, the slots) and the kinds of challenge,
  effect and condition stay in code: they are the game, not the world.

## Consequences

- A world can be written without touching Python, and a test plays a threshold of one that shares
  none of the desert's words.
- Whoever writes a world cannot drop a rule the server enforces.
- **Worse:** no source file shows the whole prompt any more. The text that is sent is held byte for
  byte in `server/tests/fixtures/prompt/`, which is the place to read it.
- **Worse:** two field descriptions in the output schema still say "the caravan", so another world
  sends these two words. They go at the next prompt change that a paid bake-off measures anyway.
- **Worse:** the client's pictures, the book's look and a few of its lines are still Salt Caravan's.
- A setting that needs a rule at a place where the prompt takes none needs a change to the engine.

## Alternatives considered

- **All judging rules in `guidance.md`:** someone writing a world could delete a rule the server
  enforces, and episodes would be repaired or dropped without anyone seeing why.
- **A template language, with the whole prompt in the folder:** the same risk, plus placeholders to
  learn.
- **The worked example as a normal challenge file:** its ids must not be in the game's content.
- **A path instead of a name:** the server installs as a package, where a path depends on the host.
- **Counts per setting:** nobody has asked for a road of twelve, the client draws for these numbers,
  and each would need its own checks.
