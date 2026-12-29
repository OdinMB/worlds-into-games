---
id: ADR-0046
title: Production keeps each run whole as JSON in one Postgres table; development and tests keep files
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: [cost]
---

# ADR-0046 · Production keeps each run whole as JSON in one Postgres table; development and tests keep files

## Context

The server runs on Render's free plan, which loses its disk at every sleep, restart and deploy, so
the run files of ADR-0016 do not survive there. The owner decided that runs go into the Postgres
instance his other projects share, and on the same day that the game may store only a fixed number
of runs, so that a flood of them cannot fill that instance
(`.plans/completed/2026-12-28_host-on-free-render.md`).

## Decision

- **Two stores behind `run/store.py`'s `RunStore`**, a protocol of `save` and `load`:
  `PostgresRunStore` when `DATABASE_URL` is set, `FileRunStore`, today's files, otherwise.
  `ENVIRONMENT=production` refuses to start without `DATABASE_URL`.
- **A run stays one document.** The table has the run's id, its state and when it was saved.
  Nothing queries inside a run, and every action replaces it whole. The column is `json`, not
  `jsonb`, which rejects the escape `\u0000`: a model could write one, and a telling already paid
  for would then fail to save.
- **`psycopg` 3 with its pool, no ORM and no migration tool.** The store creates its table when it
  opens. The first change to the table's shape brings a migration table with it.
- **Pruning.** Opening the store deletes runs not saved for 90 days. A free server starts afresh
  after every sleep, so this needs no scheduler. Files are never pruned.
- **The ceiling is 5,000 runs** (`MAX_RUNS`). At the ceiling a new run is refused with a 503 and
  words for the player, and logged as a warning; runs already stored go on being saved and read.
  The check and the insert are one statement; simultaneous starts may overshoot by a few.

How the number was chosen: on 2026-12-28, 500 finished 8-threshold runs of the rehearsal judge,
their episodes replaced by real ones from the live arbiter, took 19.4 KB each in Postgres 17.11, and
21.8 KB with only the longest episodes. So 5,000 runs take about 97 to 109 MB. A run is saved about
twenty times, and each save leaves the old row until the next vacuum, so the rest of the 250 MB the
plan allows is headroom.

## Consequences

- A run survives sleeps, restarts and deploys, and nothing about a player is stored to protect the
  instance.
- **Worse:** two stores to keep alike. One set of tests runs against both; its Postgres half needs a
  local database and is skipped without one.
- **Worse:** a flood of runs can still keep new players out until the owner deletes rows or 90 days
  pass (`.context/deployment.md` says how). Revisit the number when a real run's stored size differs
  from the measurement, or when the ceiling is reached by real players.
- **Worse:** pruning happens only when the server starts, so a server that never sleeps would not
  prune.
- ADR-0016's one seed and its file form still hold; only production no longer uses the file.

## Alternatives considered

- **Postgres everywhere:** the tests, the simulation harness and a quick local start would all need
  a database.
- **SQLite:** it lives on the same disk that is lost.
- **SQLAlchemy and Alembic:** two more dependencies for one table with three columns.
- **A limit per visitor:** it would need an address or an identifier, which is personal data the
  game does not hold.
