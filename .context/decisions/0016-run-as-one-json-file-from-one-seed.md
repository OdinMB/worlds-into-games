---
id: ADR-0016
title: A run is kept as one JSON file on the server's disk, written whole after each change, with its randomness drawn from one stored seed
status: accepted
date: 2026-11-25
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: narrative-rogue
themes: [ai-risk, cost]
---

# ADR-0016 · A run is one JSON file, written whole after each change, its randomness drawn from one seed

## Context

The first playable (`.plans/2026-11-25_first-playable.md`, confirmed by the owner on 2026-11-25)
is one local player walking one road of 8 thresholds. A run must survive a browser reload and
the dev server's `--reload`, and a test or a bug report must replay the same rolls. There is no
database yet, and the deployed game's store (the shared Postgres) is out of scope.

## Decision

- **One file per run.** `run/store.py`'s `RunStore` keeps each run as `<run id>.json` in its
  folder (`server/runs/`, gitignored, found from the package's own path). A save writes
  `<id>.json.tmp` and `os.replace`s it over the run's file, so a crash mid-write leaves the run as
  last saved. The store writes nothing until its first save, so a test or a simulator can point it
  at any folder.
- **The id is checked before the disk is touched.** A run id is a uuid4 as 32 lowercase hex
  digits; anything else is `RunNotFound` before a path is built from it.
- **The state is a frozen Pydantic model** (`run/state.py`'s `RunState`), and every action is a
  pure function from one state to the next; the file holds no player identity, only content ids,
  the player's choices and the told episodes.
- **One seed.** A run stores one integer seed, and every random choice draws from
  `random.Random(f"{seed}:{place}")` (`run.roll.rng_for`), the place naming the threshold and the
  purpose (`road`, `crew`, `items`, `<index>:parts`, `<index>:conditions`, `<index>:rumour`,
  `<index>:hook`). A resumed run, a test and a bug report reproduce the same roll, and no choice
  shifts another: the player's crew pick never moves the road.

## Consequences

- A run resumes wherever it was last saved: at its next threshold, or at its end.
- A run whose content hash differs from the loaded content is logged as a warning on load; ids it
  names may be gone, and Set out then refuses them.
- **Worse:** files on local disk do not survive a Render deploy; a deployed game needs a database
  store in place of `RunStore`, the one class it replaces (`.context/deployment.md`).
- **Worse:** `latest_open` reads every run file; fine for one player, not for many.

## Alternatives considered

- **In memory:** lost on every `--reload` and server restart.
- **SQLite:** a schema and migrations for one player and one record.
- **The shared Postgres:** the deployed game's eventual home, out of scope for a local first
  playable.
