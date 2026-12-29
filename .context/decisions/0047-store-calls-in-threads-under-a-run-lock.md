---
id: ADR-0047
title: Store calls run in worker threads, and each run's load-to-save sequence holds that run's lock
status: accepted
date: 2026-12-28
deciders: ["claude-code (AI)", "Odin Mühlenbein"]
context-repo: OdinMB/worlds-into-games
themes: []
---

# ADR-0047 · Store calls run in worker threads, and each run's load-to-save sequence holds that run's lock

## Context

The routes loaded a run, checked it, changed it and saved it without ever awaiting, so on one event
loop no two actions could interleave. ADR-0019 relied on that: "a synchronous `start` on one event
loop" made a lock per run pointless. With a database (ADR-0046) the same calls would freeze every
player's stream while one query runs, for up to the connection timeout.

## Decision

- **Stores stay synchronous** and are called through `in_thread` (`api/store_calls.py`): a worker
  thread, waited for to its end. A thread cannot be stopped, so a cancelled request keeps the run's
  lock until its save is done; let go earlier, that save could land over a later one.
- **One lock per run** (`Tellings.hold`), an `asyncio.Lock` that exists while someone uses it. Every
  route that loads a run holds it from the load to the save, and to its check whether a threshold is
  being told. Reads hold it too: without it a read could load the old run, wait, find the telling
  finished, and show the run before a threshold it has crossed.
- **A telling runs outside the lock and ends inside it**: only applying its outcome, saving and
  publishing are held. Nothing awaits between letting go of the lock and leaving the running
  tellings, so whoever waited for the lock finds the run no longer being told.
- **Shutdown cancels only tellings the model is still writing**, and waits for one that is being
  saved. The store closes after them. A crossing already paid for is not lost to a deploy.

This narrows two points of ADR-0019, which otherwise stands: its "there is none" on a per-run lock,
and its shutdown that cancels every task.

## Consequences

- One slow query delays one player, and a health check answers meanwhile.
- **Worse:** the lock lives in one process. While a deploy swaps servers, the old and the new one
  overlap for some seconds without sharing it, and the last save wins. A second server process, or
  more than one instance, needs a lock in the database first: revisit this then.
- **Worse:** every new route that changes a run must take the lock, which nothing enforces but the
  tests of the routes there are.

## Alternatives considered

- **Calling the database on the event loop:** simplest, and one slow query stalls everyone.
- **Async `psycopg`:** it does not run on Windows' default event loop, where the game is developed,
  and every test and harness call would become async.
- **Row locks in Postgres:** they would hold a connection of a pool of three through each action and
  do nothing for the file store.
